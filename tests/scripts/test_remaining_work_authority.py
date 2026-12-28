"""Direct characterization tests for scripts/remaining_work_authority.py."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest
import remaining_work_authority as rwa
from remaining_work_authority import (
    AUTHORITY_PATHS,
    H3_A04_ADOPTION_DOC,
    H3_A04_ADOPTION_STATUS,
    H3_A04_V100_CORE_JSON_REF,
    H3_A04_V100_CORE_MD_REF,
    H3_A04_V101_CORE_REF,
    H3_A04_V101_CORE_SHA256,
    _owner_adopted_planned_a04_contract_only,
    validate_implementation_authority,
)

VALID_HISTORICAL_STATE = "Tasks 4–12 were PARKED / NOT AUTHORIZED prior to Owner grant."
CONTRACT_IDS = {
    "task4_amendment": "gate0_task4_successor_amendment",
    "successor_spec": "gate0_projection_successor_spec",
    "successor_implementation_plan": "gate0_projection_successor_plan",
}


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        capture_output=True,
        check=True,
    )
    return proc.stdout.strip()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_authority_record(
    repo: Path,
    rel_path: str,
    payload: object,
) -> tuple[Path, str]:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, indent=2).encode("utf-8")
    target.write_bytes(raw)
    return target, _sha256_bytes(raw)


def _build_valid_fixture(
    tmp_path: Path,
    *,
    task_id: str = "H3-T04",
    core_version: str = "h3-t04-core-v1.0.0",
    operation_classes: list[str] | None = None,
) -> dict:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    for key, rel_path in AUTHORITY_PATHS.items():
        doc = repo / rel_path
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(f"# Governing contract: {key}\n", encoding="utf-8")

    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Add governing authority documents")
    commit_sha = _git(repo, "rev-parse", "HEAD")

    authority_inputs: dict[str, dict[str, str]] = {}
    consumed_contracts: list[dict[str, str]] = []
    for key, rel_path in AUTHORITY_PATHS.items():
        blob_oid = _git(repo, "rev-parse", f"{commit_sha}:{rel_path}")
        authority_inputs[key] = {
            "path": rel_path,
            "blob": blob_oid,
            "verified_at_commit": commit_sha,
        }
        consumed_contracts.append(
            {"id": CONTRACT_IDS[key], "fingerprint": blob_oid}
        )

    prompt_core_ref = f".orchestration/remaining-work/prompts/{task_id}/core.md"
    core_md = repo / prompt_core_ref
    core_md.parent.mkdir(parents=True, exist_ok=True)
    core_md_bytes = f"# {task_id} frozen core\n".encode()
    core_md.write_bytes(core_md_bytes)
    core_digest = _sha256_bytes(core_md_bytes)

    core_json = core_md.with_name("core.json")
    core_json_bytes = json.dumps(
        {"task_id": task_id, "version": core_version, "sha256": core_digest}
    ).encode("utf-8")
    core_json.write_bytes(core_json_bytes)
    core_json_digest = _sha256_bytes(core_json_bytes)

    record = {
        "schema_version": "owner-implementation-authorization.v1",
        "status": "AUTHORIZED_FOR_IMPLEMENTATION_AND_TEST_EXECUTION",
        "historical_state": VALID_HISTORICAL_STATE,
        "supersession": {
            "forward_only": True,
            "non_retroactive": True,
            "does_not_rewrite_historical_records": True,
        },
        "scope": {
            "frozen_cores": {
                task_id: {
                    "version": core_version,
                    "core_md_sha256": core_digest,
                    "core_json_sha256": core_json_digest,
                }
            },
            "operation_classes": (
                list(operation_classes)
                if operation_classes is not None
                else ["IMPLEMENTATION_AND_TEST_EXECUTION"]
            ),
        },
        "authority_inputs": authority_inputs,
    }
    record_rel = ".orchestration/remaining-work/authority/owner-auth.json"
    _, record_digest = _write_authority_record(repo, record_rel, record)

    node = {
        "id": task_id,
        "state": "READY",
        "prompt_core_ref": prompt_core_ref,
        "implementation_authorization_required": True,
        "implementation_authorization_ref": {
            "path": record_rel,
            "sha256": record_digest,
        },
        "consumed_contracts": consumed_contracts,
    }
    prompt_core = {"version": core_version}

    return {
        "root": repo,
        "node": node,
        "prompt_core": prompt_core,
        "core_digest": core_digest,
        "operation_class": "IMPLEMENTATION_AND_TEST_EXECUTION",
        "record": record,
        "record_rel": record_rel,
        "record_digest": record_digest,
        "commit_sha": commit_sha,
    }


def _rewrite_record(fixture: dict, record: object) -> str:
    _, new_digest = _write_authority_record(
        fixture["root"], fixture["record_rel"], record
    )
    fixture["node"]["implementation_authorization_ref"]["sha256"] = new_digest
    fixture["record_digest"] = new_digest
    return new_digest


def _setup_a04_adoption_files(
    root: Path,
    *,
    adoption_text: str | None = None,
    v100_md_bytes: bytes = b"# H3-A04 v1.0.0 core\n",
    v100_json_bytes: bytes = b'{"version": "h3-a04-core-v1.0.0"}\n',
) -> tuple[str, str]:
    doc_path = root / H3_A04_ADOPTION_DOC
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    if adoption_text is None:
        adoption_text = (
            f"# Adoption\n{H3_A04_ADOPTION_STATUS}\n"
            f"Ref: {H3_A04_V101_CORE_REF}\n"
            f"Digest: {H3_A04_V101_CORE_SHA256}\n"
        )
    doc_path.write_text(adoption_text, encoding="utf-8")

    md_path = root / H3_A04_V100_CORE_MD_REF
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_bytes(v100_md_bytes)

    json_path = root / H3_A04_V100_CORE_JSON_REF
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_bytes(v100_json_bytes)

    return _sha256_bytes(v100_md_bytes), _sha256_bytes(v100_json_bytes)


# ---------------------------------------------------------------------------
# 1. Bypass & valid pass-through
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("flag_value", [None, False, 0, 1, "true"])
def test_bypass_when_authorization_not_strictly_true(tmp_path: Path, flag_value: object) -> None:
    node: dict = {"id": "H3-T04"}
    if flag_value is not None:
        node["implementation_authorization_required"] = flag_value
    assert validate_implementation_authority(
        tmp_path, node, {}, "0" * 64, "IMPLEMENTATION_AND_TEST_EXECUTION"
    ) == (None, None)


def test_valid_authorization_returns_none_and_actual_digest(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    result = validate_implementation_authority(
        fx["root"],
        fx["node"],
        fx["prompt_core"],
        fx["core_digest"],
        fx["operation_class"],
    )
    assert result == (None, fx["record_digest"])


# ---------------------------------------------------------------------------
# 2. Stage 1: reference, path-escape, existence, hash, JSON parsing
#    (problem, None) before hashing -> (problem, actual_digest) at hash mismatch
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_ref", [None, "not-a-dict", [], 42])
def test_ref_missing_returns_none_digest(tmp_path: Path, bad_ref: object) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["implementation_authorization_ref"] = bad_ref
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_ref_missing", None)


@pytest.mark.parametrize(
    "bad_ref",
    [
        {"path": "", "sha256": "a" * 64},
        {"path": None, "sha256": "a" * 64},
        {"path": 123, "sha256": "a" * 64},
        {"path": "ok.json", "sha256": ""},
        {"path": "ok.json", "sha256": "A" * 64},
        {"path": "ok.json", "sha256": "a" * 63},
        {"path": "ok.json", "sha256": "g" * 64},
        {"path": "ok.json", "sha256": None},
    ],
)
def test_ref_invalid_returns_none_digest(tmp_path: Path, bad_ref: dict) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["implementation_authorization_ref"] = bad_ref
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_ref_invalid", None)


def test_ref_escapes_repository_via_parent_traversal(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    fx["node"]["implementation_authorization_ref"] = {
        "path": "../outside.json",
        "sha256": _sha256_bytes(b"{}"),
    }
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_ref_escapes_repository", None)


def test_ref_escapes_repository_via_symlink(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    link = fx["root"] / "escape_link.json"
    link.symlink_to(outside)
    fx["node"]["implementation_authorization_ref"] = {
        "path": "escape_link.json",
        "sha256": _sha256_bytes(b"{}"),
    }
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_ref_escapes_repository", None)


def test_record_missing_returns_none_digest(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    (fx["root"] / fx["record_rel"]).unlink()
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_missing", None)


def test_record_hash_mismatch_transitions_to_actual_digest(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["implementation_authorization_ref"]["sha256"] = "0" * 64
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_hash_mismatch", fx["record_digest"])


@pytest.mark.parametrize(
    "raw_bytes",
    [
        b"{not-json",
        b"\xff\xfe\xfd",
        b"[]",
        b'"a string"',
    ],
)
def test_record_invalid_json_or_non_dict_returns_actual_digest(
    tmp_path: Path, raw_bytes: bytes
) -> None:
    fx = _build_valid_fixture(tmp_path)
    target = fx["root"] / fx["record_rel"]
    target.write_bytes(raw_bytes)
    actual_digest = _sha256_bytes(raw_bytes)
    fx["node"]["implementation_authorization_ref"]["sha256"] = actual_digest
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_invalid", actual_digest)


# ---------------------------------------------------------------------------
# 3. Stage 2: supersession and schema checks
# ---------------------------------------------------------------------------


def test_missing_or_non_dict_supersession_returns_record_invalid(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["supersession"] = "invalid"
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_invalid", digest)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.__setitem__("schema_version", "owner-implementation-authorization.v0"),
        lambda r: r.__setitem__("status", "PARKED"),
        lambda r: r.__setitem__("historical_state", "Tasks 4-12 were PARKED / NOT AUTHORIZED"),
        lambda r: r["supersession"].__setitem__("forward_only", False),
        lambda r: r["supersession"].__setitem__("non_retroactive", None),
        lambda r: r["supersession"].__setitem__("does_not_rewrite_historical_records", "yes"),
    ],
)
def test_record_not_current_variants(tmp_path: Path, mutate) -> None:
    fx = _build_valid_fixture(tmp_path)
    mutate(fx["record"])
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_not_current", digest)


# ---------------------------------------------------------------------------
# 4. Stage 3: frozen core scope & H3-A04 owner-adopted contract-only path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.__setitem__("scope", None),
        lambda r: r["scope"].__setitem__("frozen_cores", []),
    ],
)
def test_invalid_scope_or_frozen_cores_returns_record_invalid(tmp_path: Path, mutate) -> None:
    fx = _build_valid_fixture(tmp_path)
    mutate(fx["record"])
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_invalid", digest)


@pytest.mark.parametrize("replacement", [None, "not-a-dict"])
def test_task_not_covered(tmp_path: Path, replacement: object) -> None:
    fx = _build_valid_fixture(tmp_path)
    if replacement is None:
        fx["record"]["scope"]["frozen_cores"].pop("H3-T04")
    else:
        fx["record"]["scope"]["frozen_cores"]["H3-T04"] = replacement
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_task_not_covered", digest)


def test_core_mismatch_on_version(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["prompt_core"]["version"] = "h3-t04-core-v9.9.9"
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", fx["record_digest"])


def test_core_mismatch_on_core_md_sha256(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], "f" * 64, fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", fx["record_digest"])


def test_core_mismatch_on_invalid_or_missing_core_json(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["scope"]["frozen_cores"]["H3-T04"]["core_json_sha256"] = "not-a-sha"
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", digest)


def test_core_mismatch_on_missing_core_json_file(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    (fx["root"] / fx["node"]["prompt_core_ref"]).with_name("core.json").unlink()
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", fx["record_digest"])


def test_core_mismatch_on_core_json_digest_drift(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    (fx["root"] / fx["node"]["prompt_core_ref"]).with_name("core.json").write_text(
        '{"tampered": true}\n', encoding="utf-8"
    )
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", fx["record_digest"])


def test_owner_adopted_planned_a04_contract_only_passes_direct_and_end_to_end(
    tmp_path: Path,
) -> None:
    fx = _build_valid_fixture(
        tmp_path, task_id="H3-A04", core_version="h3-a04-core-v1.0.0"
    )
    v100_md_sha, v100_json_sha = _setup_a04_adoption_files(fx["root"])
    fx["record"]["scope"]["frozen_cores"]["H3-A04"] = {
        "version": "h3-a04-core-v1.0.0",
        "core_md_sha256": v100_md_sha,
        "core_json_sha256": v100_json_sha,
    }
    digest = _rewrite_record(fx, fx["record"])

    fx["node"]["state"] = "PLANNED"
    fx["node"]["candidate_generation"] = None
    fx["node"]["overlay_ref"] = None
    prompt_core = {"version": "h3-a04-core-v1.0.1"}

    assert _owner_adopted_planned_a04_contract_only(
        fx["root"],
        fx["node"],
        fx["record"]["scope"]["frozen_cores"]["H3-A04"],
        prompt_core,
        H3_A04_V101_CORE_SHA256,
    ) is True
    assert validate_implementation_authority(
        fx["root"],
        fx["node"],
        prompt_core,
        H3_A04_V101_CORE_SHA256,
        fx["operation_class"],
    ) == (None, digest)


@pytest.mark.parametrize(
    "doc_snippet",
    [
        f"{H3_A04_ADOPTION_STATUS}\n{H3_A04_V101_CORE_SHA256}\n",
        f"{H3_A04_ADOPTION_STATUS}\n{H3_A04_V101_CORE_REF}\n",
    ],
)
def test_owner_adopted_a04_accepts_either_digest_or_core_ref_in_doc(
    tmp_path: Path, doc_snippet: str
) -> None:
    v100_md_sha, v100_json_sha = _setup_a04_adoption_files(
        tmp_path, adoption_text=doc_snippet
    )
    node = {
        "id": "H3-A04",
        "state": "PLANNED",
        "candidate_generation": None,
        "overlay_ref": None,
    }
    task = {"core_md_sha256": v100_md_sha, "core_json_sha256": v100_json_sha}
    prompt_core = {"version": "h3-a04-core-v1.0.1"}
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, node, task, prompt_core, H3_A04_V101_CORE_SHA256
    ) is True


def test_owner_adopted_planned_a04_contract_only_fail_cases(tmp_path: Path) -> None:
    v100_md_sha, v100_json_sha = _setup_a04_adoption_files(tmp_path)
    base_node = {
        "id": "H3-A04",
        "state": "PLANNED",
        "candidate_generation": None,
        "overlay_ref": None,
    }
    base_task = {"core_md_sha256": v100_md_sha, "core_json_sha256": v100_json_sha}
    base_prompt = {"version": "h3-a04-core-v1.0.1"}

    # Non-dict inputs
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, None, base_task, base_prompt, H3_A04_V101_CORE_SHA256  # type: ignore[arg-type]
    ) is False
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, None, base_prompt, H3_A04_V101_CORE_SHA256  # type: ignore[arg-type]
    ) is False
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, None, H3_A04_V101_CORE_SHA256  # type: ignore[arg-type]
    ) is False

    # Node field mismatches
    for field, bad_val in [
        ("id", "H3-A05"),
        ("state", "READY"),
        ("candidate_generation", 1),
        ("overlay_ref", "some/overlay.json"),
    ]:
        bad_node = {**base_node, field: bad_val}
        assert _owner_adopted_planned_a04_contract_only(
            tmp_path, bad_node, base_task, base_prompt, H3_A04_V101_CORE_SHA256
        ) is False

    # Prompt core version or digest mismatch
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, {"version": "h3-a04-core-v1.0.0"}, H3_A04_V101_CORE_SHA256
    ) is False
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, base_prompt, "0" * 64
    ) is False

    # Task v100 digest mismatches
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, {**base_task, "core_md_sha256": "0" * 64}, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, {**base_task, "core_json_sha256": "0" * 64}, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False

    # Adoption doc missing status or missing both digest & core ref
    doc_path = tmp_path / H3_A04_ADOPTION_DOC
    doc_path.write_text(f"{H3_A04_V101_CORE_SHA256}\n", encoding="utf-8")
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False

    doc_path.write_text(f"{H3_A04_ADOPTION_STATUS}\n", encoding="utf-8")
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False

    # Missing v100 files
    doc_path.write_text(
        f"{H3_A04_ADOPTION_STATUS}\n{H3_A04_V101_CORE_SHA256}\n", encoding="utf-8"
    )
    (tmp_path / H3_A04_V100_CORE_JSON_REF).unlink()
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False

    # Missing adoption doc file
    doc_path.unlink()
    assert _owner_adopted_planned_a04_contract_only(
        tmp_path, base_node, base_task, base_prompt, H3_A04_V101_CORE_SHA256
    ) is False


# ---------------------------------------------------------------------------
# 5. Stage 4: governing git blobs & AUTHORITY_PATHS iteration order
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.__setitem__("authority_inputs", None),
        lambda r: r["authority_inputs"].__setitem__("task4_amendment", "bad"),
        lambda r: r["authority_inputs"].pop("successor_implementation_plan"),
    ],
)
def test_invalid_authority_inputs_returns_record_invalid(tmp_path: Path, mutate) -> None:
    fx = _build_valid_fixture(tmp_path)
    mutate(fx["record"])
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_invalid", digest)


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("path", "docs/wrong-path.md"),
        ("blob", "not-40-hex"),
        ("blob", "A" * 40),
        ("verified_at_commit", "12345"),
        ("verified_at_commit", None),
    ],
)
def test_governing_contract_schema_mismatch(
    tmp_path: Path, field: str, bad_value: object
) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["authority_inputs"]["successor_spec"][field] = bad_value
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_contract_mismatch", digest)


def test_governing_blob_missing_on_blob_oid_mismatch(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["authority_inputs"]["task4_amendment"]["blob"] = "0" * 40
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_blob_missing", digest)


def test_governing_blob_missing_on_nonexistent_commit(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["authority_inputs"]["successor_spec"]["verified_at_commit"] = "f" * 40
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_blob_missing", digest)


def test_authority_paths_iteration_order_and_short_circuit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _build_valid_fixture(tmp_path)
    # First entry (task4_amendment) fails git blob check; second entry (successor_spec)
    # has a schema mismatch. Because AUTHORITY_PATHS is iterated in order, the first
    # entry must fail immediately with governing_blob_missing and never invoke git for later keys.
    fx["record"]["authority_inputs"]["task4_amendment"]["blob"] = "0" * 40
    fx["record"]["authority_inputs"]["successor_spec"]["path"] = "wrong/path.md"
    digest = _rewrite_record(fx, fx["record"])

    invoked_targets: list[str] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        if isinstance(cmd, list) and "rev-parse" in cmd:
            invoked_targets.append(cmd[-1])
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(rwa.subprocess, "run", spy_run)

    result = validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    )
    assert result == ("implementation_authorization_governing_blob_missing", digest)
    assert invoked_targets == [f"{fx['commit_sha']}:{AUTHORITY_PATHS['task4_amendment']}"]


def test_authority_paths_checks_all_three_in_exact_order_on_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fx = _build_valid_fixture(tmp_path)
    invoked_targets: list[str] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        if isinstance(cmd, list) and "rev-parse" in cmd:
            invoked_targets.append(cmd[-1])
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(rwa.subprocess, "run", spy_run)

    result = validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    )
    assert result == (None, fx["record_digest"])
    assert invoked_targets == [
        f"{fx['commit_sha']}:{path}" for path in AUTHORITY_PATHS.values()
    ]


# ---------------------------------------------------------------------------
# 6. Stage 5: consumed_contracts fingerprint matching
# ---------------------------------------------------------------------------


def test_consumed_contracts_not_a_list(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["consumed_contracts"] = "invalid"
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_contract_mismatch", fx["record_digest"])


def test_consumed_contracts_fingerprint_mismatch_and_ignores_non_dict_entries(
    tmp_path: Path,
) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["consumed_contracts"].append("ignored-non-dict")
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == (None, fx["record_digest"])

    fx["node"]["consumed_contracts"][0]["fingerprint"] = "0" * 40
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_contract_mismatch", fx["record_digest"])


# ---------------------------------------------------------------------------
# 7. Stage 6: operation class coverage
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_ops", ["IMPLEMENTATION_AND_TEST_EXECUTION", [], ["OTHER_OP"]])
def test_operation_not_covered(tmp_path: Path, bad_ops: object) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["scope"]["operation_classes"] = bad_ops
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_operation_not_covered", digest)


# ---------------------------------------------------------------------------
# 8. Multi-fault precedence & split record_invalid placement
# ---------------------------------------------------------------------------


def test_precedence_hash_mismatch_beats_invalid_json(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    raw = b"{not-valid-json"
    (fx["root"] / fx["record_rel"]).write_bytes(raw)
    actual_digest = _sha256_bytes(raw)
    fx["node"]["implementation_authorization_ref"]["sha256"] = "0" * 64
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_hash_mismatch", actual_digest)


def test_precedence_not_current_beats_missing_scope(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["status"] = "PARKED"
    fx["record"].pop("scope")
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_record_not_current", digest)


def test_precedence_core_mismatch_beats_invalid_authority_inputs(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["prompt_core"]["version"] = "wrong-version"
    fx["record"]["authority_inputs"] = "not-a-dict"
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_core_mismatch", digest)


def test_precedence_task_not_covered_beats_invalid_authority_inputs_and_operation(
    tmp_path: Path,
) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["scope"]["frozen_cores"].pop("H3-T04")
    fx["record"]["authority_inputs"] = None
    fx["record"]["scope"]["operation_classes"] = []
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_task_not_covered", digest)


def test_precedence_governing_blob_missing_beats_consumed_contracts_and_operation(
    tmp_path: Path,
) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["record"]["authority_inputs"]["task4_amendment"]["blob"] = "0" * 40
    fx["node"]["consumed_contracts"] = []
    fx["record"]["scope"]["operation_classes"] = []
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_blob_missing", digest)


def test_precedence_consumed_contracts_beats_operation_not_covered(tmp_path: Path) -> None:
    fx = _build_valid_fixture(tmp_path)
    fx["node"]["consumed_contracts"] = []
    fx["record"]["scope"]["operation_classes"] = []
    digest = _rewrite_record(fx, fx["record"])
    assert validate_implementation_authority(
        fx["root"], fx["node"], fx["prompt_core"], fx["core_digest"], fx["operation_class"]
    ) == ("implementation_authorization_governing_contract_mismatch", digest)
