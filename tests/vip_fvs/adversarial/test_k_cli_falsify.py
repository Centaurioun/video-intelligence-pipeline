"""F3 falsification lane: adversarial attacks on the K-owned ``index-sources`` CLI contract.

Lane identity: F3.  Base SHA: 8ca80b9609463eaaceacb84075b4e0abcc005c5d.
Exclusive write path: this file only.  No product code is modified here.

Everything is local and synthetic: tiny FFmpeg-generated videos, the deterministic
fake semantic runtime, temporary index roots.  No network, no model download, no
torch, no provider calls.

The tests below are written as attack/expected-safe-behavior pairs.  Where an
attack succeeded (a real product defect), the test marking the *desired* safe
contract is ``xfail(strict=True)`` with a precise reason so that the suite stays
interpretable and an accidental fix shows up as XPASS.  Passing tests assert the
verified-safe half of each claim.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import itertools
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from gate0.policy import PolicyDecision
from vip_fvs.cli import main

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from tests.vip_fvs.fixtures.materialize import materialize_fixture  # noqa: E402

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

pytestmark = pytest.mark.skipif(
    FFMPEG is None or FFPROBE is None, reason="ffmpeg/ffprobe not available"
)

_SEQ = itertools.count()


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _video(path: Path, colour: str, *, seconds: float = 2.0, fps: int = 10) -> Path:
    """Write one tiny, deterministic synthetic video."""
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            FFMPEG, "-v", "error", "-y",
            "-f", "lavfi", "-i", f"color=c={colour}:s=64x48:d={seconds}:r={fps}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path),
        ],
        check=True, capture_output=True,
    )
    return path


def _policy(revision: str, **overrides) -> dict:
    """A serialized Gate-0 DISCOVER/ALLOW decision scoped exactly to ``revision``."""
    base = dict(
        policy_decision_id=f"policy_f3_{next(_SEQ)}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )
    base.update(overrides)
    return PolicyDecision(**base).to_dict()


def _record(path: Path | str, revision: str, **overrides) -> dict:
    record = {
        "source_path": str(path),
        "revision_id": revision,
        "policy_decision": _policy(revision, **overrides),
    }
    return record


def _manifest(tmp_path: Path, payload, *, name: str = "sources.json") -> Path:
    path = tmp_path / name
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _argv(
    manifest: Path,
    index_root: Path,
    run_dir: Path,
    *,
    invocation_ref: str = "f3/attempt-1",
    query: str = "a synthetic query",
    top_k: int | str | None = None,
    fake_embedder: bool = True,
) -> list[str]:
    argv = [
        "index-sources",
        "--sources", str(manifest),
        "--index-root", str(index_root),
        "--run-dir", str(run_dir),
        "--query", query,
        "--invocation-ref", invocation_ref,
    ]
    if top_k is not None:
        argv += ["--top-k", str(top_k)]
    if fake_embedder:
        argv += ["--fake-embedder"]
    return argv


def _invoke(argv: list[str]) -> tuple[object, str, str]:
    """Call ``main`` in-process, capturing stdout/stderr and SystemExit codes."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = main(list(argv))
        except SystemExit as exc:  # argparse exits before main()'s own handler
            status = exc.code if isinstance(exc.code, int) else 1
        except BaseException as exc:  # uncaught exception == contract breach
            status = f"{type(exc).__name__}:{exc}"
    return status, out.getvalue(), err.getvalue()


def _json_lines(stdout: str) -> list[str]:
    return [line for line in stdout.splitlines() if line.strip()]


def _single_json(stdout: str) -> dict:
    lines = _json_lines(stdout)
    assert len(lines) == 1, f"expected exactly one JSON object, got {len(lines)}: {stdout!r}"
    document = json.loads(lines[0])
    assert isinstance(document, dict), f"summary must be a JSON object: {document!r}"
    return document


def _generation_dir(index_root: Path) -> Path:
    generations = sorted((index_root / "generations").iterdir())
    assert len(generations) == 1, f"expected exactly one generation, got {generations}"
    return generations[0]


def _counts(generation: Path) -> dict[str, int]:
    connection = sqlite3.connect(generation / "index.sqlite")
    try:
        return {
            table: connection.execute(f"select count(*) from {table}").fetchone()[0]
            for table in ("samples", "source_locations", "source_objects")
        }
    finally:
        connection.close()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dispositions(document: dict) -> dict[str, str]:
    return {item["revision_id"]: item["disposition"] for item in document["sources"]}


@pytest.fixture(scope="module")
def media(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    root = tmp_path_factory.mktemp("f3-media")
    not_media = root / "not-media.mp4"
    not_media.write_bytes(b"this is not a video stream")
    return SimpleNamespace(
        a=_video(root / "a.mp4", "red"),
        b=_video(root / "b.mp4", "blue"),
        green=_video(root / "green.mp4", "green"),
        not_media=not_media,
    )


def _two_source_manifest(tmp_path: Path, media: SimpleNamespace) -> Path:
    return _manifest(
        tmp_path,
        {"sources": [_record(media.a, "rev-a"), _record(media.b, "rev-b")]},
    )


# --------------------------------------------------------------------------- #
# claim 1 — idempotency / stability
# --------------------------------------------------------------------------- #
def test_claim1_second_identical_run_reports_resume_and_is_byte_stable_on_the_third(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """Identical argv over a stable index state must be byte-identical on stdout."""
    manifest = _two_source_manifest(tmp_path, media)
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    argv = _argv(manifest, index_root, run_dir)

    first_rc, first_out, _ = _invoke(argv)
    assert first_rc == 0, first_out
    first = _single_json(first_out)
    assert first["complete"] is True
    assert _dispositions(first) == {"rev-a": "INDEXED", "rev-b": "INDEXED"}
    assert len(first["hits"]) == 2, "fixture must actually produce retrievable hits"
    assert {hit["rank"] for hit in first["hits"]} == {1, 2}
    generation = _generation_dir(index_root)
    counts_after_first = _counts(generation)
    vectors_after_first = _sha256(generation / "vectors.f32")

    second_rc, second_out, _ = _invoke(argv)
    third_rc, third_out, _ = _invoke(argv)
    assert (second_rc, third_rc) == (0, 0)

    # The stability half of the claim: same inputs, same index state -> identical bytes.
    assert second_out == third_out

    second = _single_json(second_out)
    assert second["complete"] is True
    dispositions = set(_dispositions(second).values())
    assert dispositions <= {"SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}, dispositions
    assert "INDEXED" not in dispositions

    # Resume must not re-index duplicates, append rows, or rewrite the vector store,
    # and must not create a second generation.
    assert _counts(generation) == counts_after_first
    assert _sha256(generation / "vectors.f32") == vectors_after_first
    assert len(list((index_root / "generations").iterdir())) == 1

    # sort_keys=True: the summary's own key order is sorted on stdout.
    ordered_keys = [key for key, _ in json.loads(second_out, object_pairs_hook=lambda pairs: pairs)]
    assert ordered_keys == sorted(ordered_keys)


def test_claim1_resume_hits_match_the_original_invocation(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """A resumed run must return the same hits (same invocation_ref) as the first run."""
    manifest = _two_source_manifest(tmp_path, media)
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    argv = _argv(manifest, index_root, run_dir)

    _, first_out, _ = _invoke(argv)
    _, second_out, _ = _invoke(argv)

    assert _single_json(first_out)["hits"] == _single_json(second_out)["hits"]


def test_claim1_same_argv_against_a_fresh_index_root_is_reproducible(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """Pinned nondeterminism: identical argv + wiped index root must reproduce stdout."""
    manifest = _two_source_manifest(tmp_path, media)
    index_root, run_dir = tmp_path / "index-fresh", tmp_path / "run"
    argv = _argv(manifest, index_root, run_dir)

    _, first_out, _ = _invoke(argv)
    shutil.rmtree(index_root)
    _, second_out, _ = _invoke(argv)

    assert first_out == second_out


# --------------------------------------------------------------------------- #
# claim 2 — exit-code contract
# --------------------------------------------------------------------------- #
def test_claim2_success_exit_code_is_zero_and_complete_is_true(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    rc, out, err = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))
    document = _single_json(out)
    assert document["complete"] is True
    assert rc == 0
    assert err == ""


def test_claim2_per_source_failure_is_non_zero_and_still_one_json(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _manifest(
        tmp_path,
        {"sources": [_record(media.a, "rev-a"), _record(media.not_media, "rev-b")]},
    )
    rc, out, err = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))

    document = _single_json(out)
    assert document["complete"] is False
    assert rc != 0
    assert err == ""
    assert "Traceback" not in out and "Traceback" not in err
    assert _dispositions(document) == {"rev-a": "INDEXED", "rev-b": "FAILED"}
    failed = next(item for item in document["sources"] if item["revision_id"] == "rev-b")
    assert failed["error"], "a failed source must carry a non-empty error"


def test_claim2_repair_and_retry_reaches_complete_without_reindexing_the_good_source(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    manifest = _manifest(
        tmp_path, {"sources": [_record(media.a, "rev-a"), _record(broken, "rev-b")]}
    )
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    argv = _argv(manifest, index_root, run_dir)

    first_rc, first_out, _ = _invoke(argv)
    assert first_rc != 0
    assert _single_json(first_out)["complete"] is False

    _video(broken, "green")
    second_rc, second_out, err = _invoke(argv)
    assert second_rc == 0, second_out or err
    document = _single_json(second_out)
    assert document["complete"] is True
    assert _dispositions(document) == {"rev-a": "SKIPPED_UNCHANGED", "rev-b": "INDEXED"}


def test_claim2_all_sources_failing_still_emits_one_json_and_non_zero(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _manifest(tmp_path, {"sources": [_record(media.not_media, "rev-a")]})
    rc, out, err = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))

    document = _single_json(out)
    assert document["complete"] is False
    assert rc != 0
    assert document["hits"] == []
    assert _dispositions(document) == {"rev-a": "FAILED"}
    assert err == ""


def test_claim2_subprocess_failure_path_emits_one_json_and_no_traceback(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _manifest(
        tmp_path,
        {"sources": [_record(media.a, "rev-a"), _record(media.not_media, "rev-b")]},
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(["src", "experiments"])
    completed = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli"]
        + _argv(manifest, tmp_path / "index", tmp_path / "run"),
        cwd=REPOSITORY_ROOT, env=environment, capture_output=True, text=True, check=False,
    )

    assert completed.returncode != 0
    assert "Traceback" not in completed.stderr
    assert "Traceback" not in completed.stdout
    document = _single_json(completed.stdout)
    assert document["complete"] is False
    assert _dispositions(document) == {"rev-a": "INDEXED", "rev-b": "FAILED"}


# --------------------------------------------------------------------------- #
# claim 3 — exactly-one-JSON-output invariant
# --------------------------------------------------------------------------- #
def test_claim3_exactly_one_json_on_success_failure_and_malformed_manifest(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    index_root, run_dir = tmp_path / "index", tmp_path / "run"

    good = _two_source_manifest(tmp_path, media)
    _, good_out, _ = _invoke(_argv(good, index_root, run_dir, invocation_ref="one"))
    _single_json(good_out)

    failing = _manifest(tmp_path, {"sources": [_record(media.not_media, "rev-a")]}, name="fail.json")
    _, fail_out, _ = _invoke(_argv(failing, index_root, run_dir, invocation_ref="two"))
    _single_json(fail_out)

    malformed = _manifest(tmp_path, '{"sources": [', name="malformed.json")
    _, bad_out, _ = _invoke(_argv(malformed, tmp_path / "index-2", run_dir))
    assert set(_single_json(bad_out)) == {"all_checks_passed", "error"}

    not_an_object = _manifest(tmp_path, [1, 2, 3], name="list.json")
    _, list_out, _ = _invoke(_argv(not_an_object, tmp_path / "index-3", run_dir))
    assert set(_single_json(list_out)) == {"all_checks_passed", "error"}


def test_claim3_argv_level_errors_refuse_without_side_effects(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """Argparse-level refusals must be non-zero and must not touch the index root."""
    manifest = _two_source_manifest(tmp_path, media)

    rc, out, err = _invoke(_argv(manifest, tmp_path / "index-a", tmp_path / "run-a", fake_embedder=False))
    assert rc != 0
    assert not (tmp_path / "index-a").exists()
    assert "required: --fake-embedder" in err

    rc, out, err = _invoke(_argv(manifest, tmp_path / "index-b", tmp_path / "run-b", top_k="abc"))
    assert rc != 0
    assert not (tmp_path / "index-b").exists()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "EXACTLY-ONE-JSON SCOPE BREAK: argparse errors are raised by _parser().parse_args() "
        "BEFORE main()'s try/except, so stdout carries ZERO JSON documents (usage goes to "
        "stderr, exit 2).  Observed for both `--fake-embedder` omitted and `--top-k abc`."
    ),
)
def test_claim3_argv_level_malformed_input_also_emits_exactly_one_json(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    rc, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run", fake_embedder=False))
    assert rc != 0
    _single_json(out)


# --------------------------------------------------------------------------- #
# claim 4 — fail-closed input validation, no partial index writes
# --------------------------------------------------------------------------- #
def _case_record_not_object(media, tmp_path):
    return {"sources": ["not-a-record"]}


def _case_policy_absent(media, tmp_path):
    return {"sources": [{"source_path": str(media.a), "revision_id": "rev-a"}]}


def _case_policy_not_object(media, tmp_path):
    return {"sources": [{"source_path": str(media.a), "revision_id": "rev-a", "policy_decision": "nope"}]}


def _case_scope_mismatch(media, tmp_path):
    return {
        "sources": [
            {
                "source_path": str(media.a),
                "revision_id": "rev-a",
                "policy_decision": _policy("rev-other"),
            }
        ]
    }


def _case_scope_multi(media, tmp_path):
    return {
        "sources": [
            {
                "source_path": str(media.a),
                "revision_id": "rev-a",
                "policy_decision": _policy("rev-a", revision_scope=("rev-a", "rev-b")),
            }
        ]
    }


def _case_scope_bare_string_single_char(media, tmp_path):
    # A bare JSON string scope coerces via tuple("a") == ("a",); only observable for 1-char ids.
    # PolicyDecision.to_dict() would re-list the scope, so the raw manifest is hand-built.
    policy = _policy("a")
    policy["revision_scope"] = "a"
    return {"sources": [{"source_path": str(media.a), "revision_id": "a", "policy_decision": policy}]}


def _case_policy_denied(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a", decision="DENY")]}


def _case_policy_ineffective(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a", effective_at_use=False)]}


def _case_policy_wrong_purpose(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a", purpose="PROCESS")]}


def _case_policy_expired(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a", expires_at="2000-01-01T00:00:00Z")]}


def _case_policy_revoked(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a", revocation_ref="revocation-1")]}


def _case_duplicate_revision(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a"), _record(media.b, "rev-a")]}


def _case_duplicate_location(media, tmp_path):
    return {"sources": [_record(media.a, "rev-a"), _record(media.a, "rev-b")]}


def _case_duplicate_content(media, tmp_path):
    copy = tmp_path / "a-copy.mp4"
    shutil.copy2(media.a, copy)
    return {"sources": [_record(media.a, "rev-a"), _record(copy, "rev-c")]}


def _case_source_path_is_directory(media, tmp_path):
    return {"sources": [{"source_path": str(tmp_path), "revision_id": "rev-a", "policy_decision": _policy("rev-a")}]}


def _case_source_path_missing_key(media, tmp_path):
    return {"sources": [{"revision_id": "rev-a", "policy_decision": _policy("rev-a")}]}


def _case_nonexistent_source_path(media, tmp_path):
    return {"sources": [_record(tmp_path / "does-not-exist.mp4", "rev-a")]}


def _case_source_path_wrong_type(media, tmp_path):
    return {"sources": [{"source_path": 5, "revision_id": "rev-a", "policy_decision": _policy("rev-a")}]}


def _case_revision_id_is_content_digest(media, tmp_path):
    return {"sources": [_record(media.a, "a" * 64)]}


# case id -> (manifest factory, expected stable error code or None)
_REFUSAL_CASES = {
    "missing_sources_key": (lambda m, t: {"not_sources": []}, "INVALID_MULTISOURCE_MANIFEST"),
    "empty_sources": (lambda m, t: {"sources": []}, "INVALID_MULTISOURCE_MANIFEST"),
    "non_list_sources": (lambda m, t: {"sources": {"rev-a": 1}}, "INVALID_MULTISOURCE_MANIFEST"),
    "top_level_list": (lambda m, t: "[]", "INVALID_MULTISOURCE_MANIFEST"),
    "malformed_json": (lambda m, t: "{not json", None),
    "record_not_object": (_case_record_not_object, "INVALID_MULTISOURCE_SOURCE_RECORD"),
    "missing_revision_id": (
        lambda m, t: {"sources": [{"source_path": str(m.a), "policy_decision": _policy("rev-a")}]},
        "SOURCE_REVISION_ID_REQUIRED",
    ),
    "blank_revision_id": (
        lambda m, t: {"sources": [{"source_path": str(m.a), "revision_id": "   ", "policy_decision": _policy("rev-a")}]},
        "SOURCE_REVISION_ID_REQUIRED",
    ),
    "non_string_revision_id": (
        lambda m, t: {"sources": [{"source_path": str(m.a), "revision_id": ["rev-a"], "policy_decision": _policy("rev-a")}]},
        "SOURCE_REVISION_ID_REQUIRED",
    ),
    "revision_id_is_content_digest": (_case_revision_id_is_content_digest, None),
    "policy_absent": (_case_policy_absent, "SOURCE_POLICY_RECORD_REQUIRED"),
    "policy_not_object": (_case_policy_not_object, "SOURCE_POLICY_RECORD_REQUIRED"),
    "policy_scope_mismatch": (_case_scope_mismatch, "SOURCE_POLICY_REVISION_MISMATCH"),
    "policy_scope_multi_revision": (_case_scope_multi, "SOURCE_POLICY_REVISION_MISMATCH"),
    "policy_denied": (_case_policy_denied, "SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"),
    "policy_ineffective": (_case_policy_ineffective, "SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"),
    "policy_wrong_purpose": (_case_policy_wrong_purpose, "SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"),
    "policy_expired": (_case_policy_expired, "SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"),
    "policy_revoked": (_case_policy_revoked, None),
    "source_path_is_directory": (_case_source_path_is_directory, "SOURCE_UNREADABLE"),
    "source_path_missing_key": (_case_source_path_missing_key, "SOURCE_UNREADABLE"),
    "nonexistent_source_path": (_case_nonexistent_source_path, None),
    "source_path_wrong_type": (_case_source_path_wrong_type, None),
    "duplicate_revision_ids": (_case_duplicate_revision, "DUPLICATE_SOURCE_REVISION"),
    "duplicate_locations": (_case_duplicate_location, "DUPLICATE_SOURCE_LOCATION"),
    "duplicate_content_different_locations": (_case_duplicate_content, "AMBIGUOUS_DUPLICATE_CONTENT"),
}


@pytest.mark.parametrize("case", sorted(_REFUSAL_CASES))
def test_claim4_invalid_input_is_refused_with_stable_error_and_no_index_writes(
    case: str, tmp_path: Path, media: SimpleNamespace
) -> None:
    factory, expected_code = _REFUSAL_CASES[case]
    manifest = _manifest(tmp_path, factory(media, tmp_path), name=f"{case}.json")
    index_root, run_dir = tmp_path / "index", tmp_path / "run"

    rc, out, err = _invoke(_argv(manifest, index_root, run_dir))

    assert rc != 0, f"{case} was accepted: {out!r}"
    assert "Traceback" not in out and "Traceback" not in err
    document = _single_json(out)
    assert "complete" not in document, f"{case} produced a success-shaped summary: {document!r}"
    assert isinstance(document.get("error"), str) and document["error"]
    if expected_code is not None:
        assert document["error"].startswith(expected_code), document["error"]
    # Fail-closed also means no partial index: no generation may exist at all.
    assert not (index_root / "generations").exists(), f"{case} wrote a generation"


def test_claim4_empty_and_non_list_and_missing_sources_are_all_refused(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """(Redundant-on-purpose triple check of the three manifest-shape attacks.)"""
    for name, payload in (
        ("missing", {"other": 1}),
        ("empty", {"sources": []}),
        ("non-list", {"sources": "rev-a"}),
    ):
        manifest = _manifest(tmp_path, payload, name=f"{name}.json")
        rc, out, _ = _invoke(_argv(manifest, tmp_path / name / "index", tmp_path / name / "run"))
        assert rc == 1
        assert _single_json(out)["error"] == "INVALID_MULTISOURCE_MANIFEST"


def test_claim4_manifest_path_that_is_a_directory_is_refused(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    directory = tmp_path / "manifest-dir"
    directory.mkdir()
    rc, out, err = _invoke(_argv(directory, tmp_path / "index", tmp_path / "run"))
    assert rc != 0
    assert "Traceback" not in out and "Traceback" not in err
    assert _single_json(out)["error"]
    assert not (tmp_path / "index").exists()


def test_claim4_bare_string_revision_scope_is_refused(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _manifest(tmp_path, _case_scope_bare_string_single_char(media, tmp_path))
    rc, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))
    assert rc != 0, out


def test_claim4_invocation_reusing_a_revision_id_for_new_bytes_is_refused(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """The refusal half of the revision-reuse attack does hold (non-zero + one JSON)."""
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    first = _manifest(tmp_path, {"sources": [_record(media.a, "rev-a")]}, name="first.json")
    second = _manifest(tmp_path, {"sources": [_record(media.green, "rev-a")]}, name="second.json")

    rc, out, _ = _invoke(_argv(first, index_root, run_dir))
    assert rc == 0, out
    assert _single_json(out)["complete"] is True

    rc, out, err = _invoke(_argv(second, index_root, run_dir))
    assert rc != 0
    assert "Traceback" not in out and "Traceback" not in err
    document = _single_json(out)
    assert isinstance(document.get("error"), str) and document["error"]


def test_claim4_revision_reuse_with_new_location_leaves_no_partial_index_write(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    first = _manifest(tmp_path, {"sources": [_record(media.a, "rev-a")]}, name="first.json")
    second = _manifest(tmp_path, {"sources": [_record(media.green, "rev-a")]}, name="second.json")

    rc, out, _ = _invoke(_argv(first, index_root, run_dir))
    assert rc == 0, out
    generation = _generation_dir(index_root)
    counts_before = _counts(generation)

    rc, out, _ = _invoke(_argv(second, index_root, run_dir))
    assert rc != 0, out
    assert _counts(generation) == counts_before, "refused invocation mutated the persistent index"


# --------------------------------------------------------------------------- #
# claim 5 — --fake-embedder is genuinely required
# --------------------------------------------------------------------------- #
def test_claim5_omitting_fake_embedder_refuses_before_any_indexing(
    tmp_path: Path, media: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.coordinator as coordinator

    def _forbidden(*args, **kwargs):
        raise AssertionError("indexing must not run when --fake-embedder is omitted")

    monkeypatch.setattr(coordinator, "run_multi_source", _forbidden)
    manifest = _two_source_manifest(tmp_path, media)
    rc, out, err = _invoke(
        _argv(manifest, tmp_path / "index", tmp_path / "run", fake_embedder=False)
    )

    assert rc == 2, f"argparse must refuse with its usage exit code, got {rc!r}: {out!r}"
    assert not (tmp_path / "index").exists()
    assert _json_lines(out) == []
    assert "required: --fake-embedder" in err


def test_claim5_fake_embedder_does_not_accept_an_explicit_value(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    argv = _argv(manifest, tmp_path / "index", tmp_path / "run") + ["--fake-embedder=false"]
    rc, out, _ = _invoke(argv)
    assert rc == 2, f"an explicit store_true value must be refused, got {rc!r}: {out!r}"
    assert not (tmp_path / "index").exists()
    assert _json_lines(out) == []


# --------------------------------------------------------------------------- #
# claim 6 — invalid --top-k
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("top_k", [0, -1, -25])
def test_claim6_zero_or_negative_top_k_is_refused(
    top_k: int, tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    rc, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run", top_k=top_k))

    assert rc is not None and rc != 0
    document = _single_json(out)
    assert document.get("error") == "INVALID_TOP_K"
    assert not (tmp_path / "index" / "generations").exists()


@pytest.mark.parametrize("top_k", ["abc", "1.5", ""])
def test_claim6_non_integer_top_k_is_refused(
    top_k: str, tmp_path: Path, media: SimpleNamespace
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    rc, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run", top_k=top_k))

    assert rc != 0
    assert not (tmp_path / "index").exists()


# --------------------------------------------------------------------------- #
# claim 7 — consistent path resolution / no CWD-dependent duplicate generation
# --------------------------------------------------------------------------- #
def test_claim7_absolute_paths_resume_one_generation_from_a_different_cwd(
    tmp_path: Path, media: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _two_source_manifest(tmp_path, media)
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    argv = _argv(manifest, index_root, run_dir)

    monkeypatch.chdir(REPOSITORY_ROOT)
    first_rc, first_out, _ = _invoke(argv)
    assert first_rc == 0
    first = _single_json(first_out)

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    second_rc, second_out, _ = _invoke(argv)

    second = _single_json(second_out)
    assert second_rc == 0
    assert second["generation_id"] == first["generation_id"]
    assert _dispositions(second) == {"rev-a": "SKIPPED_UNCHANGED", "rev-b": "SKIPPED_UNCHANGED"}
    assert second["hits"] == first["hits"]
    assert len(list((index_root / "generations").iterdir())) == 1


@pytest.mark.xfail(
    strict=True,
    reason=(
        "CWD-DEPENDENT SOURCE IDENTITY (claim 7): a relative `source_path` is resolved against "
        "the process CWD (`Path(...).resolve(strict=True)` in src/vip_fvs/cli.py:302), not against "
        "the manifest's directory.  Observed: the same manifest fails with FileNotFoundError from "
        "one CWD and binds different bytes to the same revision_id from another CWD."
    ),
)
def test_claim7_relative_source_path_resolves_against_the_manifest_directory(
    tmp_path: Path, media: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    declared = tmp_path / "declared"
    declared.mkdir()
    video = _video(declared / "rel.mp4", "blue")
    manifest = _manifest(
        declared,
        {"sources": [{"source_path": "rel.mp4", "revision_id": "rev-rel", "policy_decision": _policy("rev-rel")}]},
    )
    assert video.is_file()

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    rc, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))
    assert rc == 0, out


# --------------------------------------------------------------------------- #
# claim 8 — no regression of pre-existing CLI behavior
# --------------------------------------------------------------------------- #
def test_claim8_run_subcommand_still_completes_in_process(tmp_path: Path) -> None:
    source = materialize_fixture("cfr_4s_shape", tmp_path)
    rc, out, err = _invoke([
        "run",
        "--source", str(source),
        "--query", "target phrase",
        "--index-root", str(tmp_path / "index"),
        "--fake-embedder",
        "--scenario", "cfr_4s_shape",
        "--run-dir", str(tmp_path / "run"),
    ])
    document = _single_json(out)
    assert rc == 0
    assert err == ""
    assert document["all_checks_passed"] is True
    assert document["export_eligible"] is False


# --------------------------------------------------------------------------- #
# pinned extras surfaced while attacking the claims
# --------------------------------------------------------------------------- #
def test_pinned_corrupt_index_store_still_yields_exactly_one_json(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    index_root, run_dir = tmp_path / "index", tmp_path / "run"
    manifest = _manifest(tmp_path, {"sources": [_record(media.a, "rev-a")]})
    rc, out, _ = _invoke(_argv(manifest, index_root, run_dir))
    assert rc == 0, out
    generation = _generation_dir(index_root)
    (generation / "index.sqlite").write_bytes(b"not a database at all")

    rc, out, _ = _invoke(_argv(manifest, index_root, run_dir))
    assert isinstance(rc, int) and rc != 0, out
    _single_json(out)


def test_pinned_error_summary_uses_a_different_schema_than_success(
    tmp_path: Path, media: SimpleNamespace
) -> None:
    """Observation, not a failure: error output is not self-describing like success output."""
    manifest = _manifest(tmp_path, {"sources": []})
    _, out, _ = _invoke(_argv(manifest, tmp_path / "index", tmp_path / "run"))
    error_document = _single_json(out)
    assert "schema" not in error_document
    assert "complete" not in error_document
    assert set(error_document) == {"all_checks_passed", "error"}
