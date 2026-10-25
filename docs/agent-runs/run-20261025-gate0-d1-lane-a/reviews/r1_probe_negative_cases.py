"""R1 probe: negative cases 1 and 2 for the Gate-0 D-1 authorized_local seam.

Independent of the implementer's tests: R1's own spies (builtins/open/os/pathlib
accessors + function spies) prove the refusal happens BEFORE any source, model,
manifest or config access, and that forged/relabelled declarations can never
produce evidence or a PASS.

Run from the candidate archive with PYTHONPATH=src:experiments:scripts.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from r1_probe_common import (  # noqa: E402
    FunctionSpy,
    Spy,
    calls,
    expect,
    json_stdout,
    paths_touching,
    run_cli,
)

CAND = pathlib.Path("/tmp/g0d1-r1-scratch/cand")
CONFIG = CAND / "config/gate0/default.json"
RESULTS: dict[str, Any] = {}


def _decl(**overrides: Any) -> dict:
    doc: dict[str, Any] = {
        "schema_version": "gate0.authorized-corpus.v1",
        "corpus_kind": "authorized_local_corpus_not_experiment_evidence",
        "revisions": [
            {
                "revision_id": "rev_alpha",
                "occurrence_id": "occ_alpha",
                "content_id": "content_alpha",
                "locator": "media/alpha.mp4",
                "relation_ids": ["rev_beta"],
                "split": "EVALUATION",
                "window_count": 18,
                "selected_stream_index": 0,
                "declared_byte_count": 123456,
                "declared_content_sha256": "a" * 64,
            },
            {
                "revision_id": "rev_beta",
                "occurrence_id": "occ_beta",
                "content_id": "content_beta",
                "locator": "media/beta.mp4",
                "relation_ids": ["rev_alpha"],
                "split": "EVALUATION",
                "window_count": 18,
                "selected_stream_index": 0,
                "declared_byte_count": 234567,
                "declared_content_sha256": "b" * 64,
            },
            {
                "revision_id": "rev_dev",
                "occurrence_id": "occ_dev",
                "content_id": "content_dev",
                "locator": "media/dev.mp4",
                "relation_ids": [],
                "split": "DEVELOPMENT",
                "window_count": 5,
                "selected_stream_index": 0,
                "declared_byte_count": 345678,
                "declared_content_sha256": "c" * 64,
            },
        ],
        "relations": [["rev_alpha", "rev_beta"]],
        "evaluation_revision_ids": ["rev_alpha", "rev_beta"],
        "development_revision_id": "rev_dev",
        "provenance": {"rights": "OWNER_LOCAL_ATTESTED", "retention": "LOCAL_ONLY"},
        "policy": {"local_only": True, "egress": "DENY"},
    }
    doc.update(overrides)
    return doc


def _write(path: pathlib.Path, document: Any) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(document, (dict, list)):
        path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    else:
        path.write_text(str(document), encoding="utf-8")
    return path


def _make_root(base: pathlib.Path, name: str, declaration: Any) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    root = base / name / "input"
    out = base / name / "out"
    run = out / "r1"
    root.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    _write(root / "authorized-corpus.json", declaration)
    return root, out, run


def _cli_args(stage: str, root: pathlib.Path, out: pathlib.Path, run: pathlib.Path) -> list[str]:
    return [
        stage,
        "--run", str(run),
        "--config", str(CONFIG),
        "--input-root", str(root),
        "--output-root", str(out),
        "--run-id", "r1",
    ]


def _artifact_files(out: pathlib.Path) -> list[str]:
    if not out.exists():
        return []
    return sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())


def _refusal_checks(tag: str, root: pathlib.Path, out: pathlib.Path, rc: int, stdout: str,
                    measure: FunctionSpy, snap: FunctionSpy, corpus_call: FunctionSpy,
                    exec_call: FunctionSpy, probe: FunctionSpy, decode: FunctionSpy,
                    load_cpu: FunctionSpy) -> dict:
    payload = json_stdout(stdout)
    expect(rc == 20, f"{tag}: exit code {rc} != 20")
    expect(payload.get("status") == "BLOCKED_PREREQUISITE", f"{tag}: status {payload.get('status')!r}")
    expect(payload.get("evidence_state") == "NOT_OBSERVED", f"{tag}: evidence_state {payload.get('evidence_state')!r}")
    expect(payload.get("source_access_attempted") is False, f"{tag}: source_access_attempted")
    blockers = payload.get("blockers") or []
    expect("D2_AUTHORIZED_CORPUS_INPUTS_PENDING" in blockers, f"{tag}: D2 blocker missing")
    expect("D3_EXECUTION_NOT_AUTHORIZED" in blockers, f"{tag}: D3 blocker missing")
    expect(payload.get("reason") == "AUTHORIZED_LOCAL_EXECUTION_NOT_AUTHORIZED", f"{tag}: reason")
    for fragment in ("media/alpha.mp4", "media/beta.mp4", "media/dev.mp4"):
        expect(not paths_touching(fragment), f"{tag}: declared source touched: {paths_touching(fragment)}")
    expect(not calls(suffix="run_manifest.json"), f"{tag}: run_manifest read")
    expect(not calls(suffix="default.json"), f"{tag}: config read")
    expect(not calls(suffix="synthetic-corpus.json"), f"{tag}: synthetic corpus read")
    expect(not calls(suffix="media-corpus.json"), f"{tag}: media corpus read")
    for spy, label in (
        (measure, "measure_revision"), (snap, "snapshot_source"),
        (corpus_call, "measure_corpus"), (exec_call, "execution.execute_stage"),
        (probe, "FfprobeAdapter.probe"), (decode, "decode_frames"),
        (load_cpu, "LocalSiglipEmbeddingAdapter.load_cpu"),
    ):
        expect(len(spy.calls) == 0, f"{tag}: {label} called {len(spy.calls)}x")
    arts = _artifact_files(out)
    expect(arts == [], f"{tag}: output artifacts written: {arts}")
    blob = stdout + json.dumps(payload)
    for forbidden in ("MEASURED", "\"PASS\"", "\"VALID\""):
        expect(forbidden not in blob, f"{tag}: forbidden evidence token {forbidden}")
    return payload


def _run_with_spies(stage: str, root: pathlib.Path, out: pathlib.Path, run: pathlib.Path) -> tuple[int, str, dict]:
    import gate0.adapters.siglip_local as siglip
    import gate0.execution as execution
    import gate0.media.probe as probe_module
    import gate0.media.decode as decode_module
    import gate0.media_experiment as media
    from gate0.media.probe import FfprobeAdapter

    with Spy() as spy, \
            FunctionSpy(media, "measure_revision") as measure, \
            FunctionSpy(media, "snapshot_source") as snap, \
            FunctionSpy(media, "measure_corpus") as corpus_call, \
            FunctionSpy(execution, "execute_stage") as exec_call, \
            FunctionSpy(FfprobeAdapter, "probe") as probe, \
            FunctionSpy(decode_module, "decode_frames") as decode, \
            FunctionSpy(siglip.LocalSiglipEmbeddingAdapter, "load_cpu") as load_cpu:
        rc, stdout, stderr = run_cli(_cli_args(stage, root, out, run), cwd=str(CAND))
    expect(not spy_errors(stderr), f"unexpected stderr: {stderr[:400]}")
    payload = _refusal_checks(stage, root, out, rc, stdout, measure, snap, corpus_call,
                              exec_call, probe, decode, load_cpu)
    return rc, stdout, payload


def spy_errors(stderr: str) -> bool:
    return bool(stderr.strip())


def case_valid_declaration(base: pathlib.Path) -> None:
    """Negative case 1: valid real-corpus declaration without D-2/D-3."""
    for stage in ("inventory", "report", "label"):
        root, out, run = _make_root(base, f"valid_{stage}", _decl())
        rc, stdout, payload = _run_with_spies(stage, root, out, run)
        RESULTS[f"negative1_{stage}"] = {
            "rc": rc, "status": payload["status"], "evidence_state": payload["evidence_state"],
            "blockers": payload["blockers"], "declaration_error": payload.get("declaration_error"),
            "declaration_digest": payload.get("declaration_digest"),
            "stdout": stdout.strip(),
        }
        expect(payload.get("declaration_error") is None, f"{stage}: valid declaration errored")
        expect(len(str(payload.get("declaration_digest"))) == 64, f"{stage}: digest missing")


def case_mixed_root(base: pathlib.Path) -> None:
    """Declaration plus pre-existing synthetic/media files must still refuse (no fallback)."""
    root, out, run = _make_root(base, "mixed", _decl())
    for name in ("synthetic-corpus.json", "synthetic-labels.json", "synthetic-query-vectors.json", "media-corpus.json"):
        _write(root / name, {"schema_version": "junk", "trap": name})
    rc, stdout, payload = _run_with_spies("inventory", root, out, run)
    RESULTS["negative1_mixed_root_no_fallback"] = {"rc": rc, "stdout": stdout.strip()}
    expect("synthetic-corpus.json" not in stdout.lower(), "mixed root: synthetic fallback leaked")


def case_execute_stage_direct(base: pathlib.Path) -> None:
    """Defence in depth: execute_stage must raise before _load_inputs."""
    import gate0.execution as execution
    import gate0.media_experiment as media
    import gate0.media.probe as probe_module
    import gate0.media.decode as decode_module
    from gate0.media.probe import FfprobeAdapter

    root, out, run = _make_root(base, "direct", _decl())
    _write(root / "synthetic-corpus.json", {"schema_version": "junk"})
    with Spy(), \
            FunctionSpy(media, "measure_revision") as measure, \
            FunctionSpy(media, "snapshot_source") as snap, \
            FunctionSpy(media, "measure_corpus") as corpus_call, \
            FunctionSpy(execution, "_load_inputs") as load_inputs, \
            FunctionSpy(FfprobeAdapter, "probe") as probe, \
            FunctionSpy(decode_module, "decode_frames") as decode:
        try:
            execution.execute_stage(
                "inventory", run=run, config_path=CONFIG, input_root=root,
                output_root=out, run_id="r1",
            )
            raise AssertionError("execute_stage did not raise")
        except execution.AuthorizedLocalError as exc:
            expect(exc.reason == "AUTHORIZED_LOCAL_EXECUTION_NOT_AUTHORIZED", f"direct reason {exc.reason}")
        expect(len(load_inputs.calls) == 0, "direct: _load_inputs called")
        expect(len(measure.calls) == 0 and len(snap.calls) == 0, "direct: media measured")
        expect(len(corpus_call.calls) == 0, "direct: measure_corpus called")
        expect(len(probe.calls) == 0 and len(decode.calls) == 0, "direct: probe/decode called")
        expect(not paths_touching("synthetic-corpus.json"), "direct: synthetic corpus read")
        expect(not calls(suffix="run_manifest.json"), "direct: manifest read")
        expect(_artifact_files(out) == [], "direct: artifacts written")
    RESULTS["negative1_execute_stage_defence_in_depth"] = {"raised": "AuthorizedLocalError", "source_io": "none"}


def case_forged(base: pathlib.Path) -> None:
    """Negative case 2: forged/relabelled authorized_local can never be evidence."""
    # F1: authorized-schema declaration carrying a generated-fixture marker.
    forged_marker = _decl(provenance={"rights": "LOCAL_GENERATED_MEDIA", "retention": "LOCAL_ONLY"})
    root, out, run = _make_root(base, "forged_marker", forged_marker)
    rc, stdout, payload = _run_with_spies("inventory", root, out, run)
    expect(rc == 20 and payload["status"] == "BLOCKED_PREREQUISITE", "forged marker: not blocked")
    expect("FORGED" in str(payload.get("declaration_error")), f"forged marker: error {payload.get('declaration_error')!r}")
    RESULTS["negative2_forged_marker"] = {"rc": rc, "error": payload.get("declaration_error")}

    # F2/F3: real generated media corpus body, renamed and then relabelled.
    media_root = base / "media_fixture"
    sys.path.insert(0, str(CAND / "tests/gate0/fixtures/generated-media"))
    sys.path.insert(0, str(CAND / "tests/gate0/media"))
    sys.path.insert(0, str(CAND / "tests/gate0/fixtures/synthetic-input"))
    import build_media_corpus  # type: ignore

    build_media_corpus.build_media_input(media_root)
    media_doc = json.loads((media_root / "media-corpus.json").read_text())

    renamed_root, renamed_out, renamed_run = _make_root(base, "renamed_media", media_doc)
    rc1, stdout1, payload1 = _run_with_spies("inventory", renamed_root, renamed_out, renamed_run)
    expect(rc1 == 20 and payload1["status"] == "BLOCKED_PREREQUISITE", "renamed media: not blocked")
    RESULTS["negative2_rename_generated_media_corpus"] = {
        "rc": rc1, "error": payload1.get("declaration_error"),
        "stdout": stdout1.strip(),
    }

    relabelled = json.loads(json.dumps(media_doc))
    relabelled["schema_version"] = "gate0.authorized-corpus.v1"
    relabelled["corpus_kind"] = "authorized_local_corpus_not_experiment_evidence"
    relabel_root, relabel_out, relabel_run = _make_root(base, "relabelled_media", relabelled)
    rc2, stdout2, payload2 = _run_with_spies("inventory", relabel_root, relabel_out, relabel_run)
    expect(rc2 == 20 and payload2["status"] == "BLOCKED_PREREQUISITE", "relabelled media: not blocked")
    expect(payload2.get("declaration_error"), "relabelled media: silently accepted declaration")
    RESULTS["negative2_relabel_generated_media_corpus"] = {
        "rc": rc2, "error": payload2.get("declaration_error"), "stdout": stdout2.strip(),
    }

    # Relabelled media corpus must not run even at execute_stage level.
    import gate0.execution as execution
    try:
        execution.execute_stage("inventory", run=relabel_run, config_path=CONFIG,
                                input_root=relabel_root, output_root=relabel_out, run_id="r1")
        raise AssertionError("relabelled media corpus executed")
    except execution.AuthorizedLocalError:
        pass
    RESULTS["negative2_relabel_execute_stage"] = {"raised": "AuthorizedLocalError"}


def case_malformed(base: pathlib.Path) -> None:
    """Every malformed declaration refuses and never falls back."""
    mutations: dict[str, Any] = {
        "invalid_json": "{not json",
        "empty_object": {},
        "json_array": [],
        "wrong_schema": _decl(schema_version="gate0.media-corpus.v1"),
        "wrong_kind": _decl(corpus_kind="generated_synthetic_media_not_experiment_evidence"),
        "absolute_locator": _decl(revisions=[{**_decl()["revisions"][0], "locator": "/abs/alpha.mp4"},
                                             _decl()["revisions"][1], _decl()["revisions"][2]]),
        "parent_traversal": _decl(revisions=[{**_decl()["revisions"][0], "locator": "../alpha.mp4"},
                                             _decl()["revisions"][1], _decl()["revisions"][2]]),
        "duplicate_revision": _decl(revisions=[_decl()["revisions"][0], _decl()["revisions"][0],
                                               _decl()["revisions"][2]]),
        "split_mismatch": _decl(evaluation_revision_ids=["rev_alpha"]),
        "placeholder_provenance": _decl(provenance={"rights": "NOT_OBSERVED"}),
        "cross_split_relation": _decl(relations=[["rev_alpha", "rev_dev"]]),
        "missing_development": _decl(development_revision_id="rev_missing"),
        "extra_revision_field": _decl(revisions=[{**_decl()["revisions"][0], "generation": "x"},
                                                 _decl()["revisions"][1], _decl()["revisions"][2]]),
        "bad_window_count": _decl(revisions=[{**_decl()["revisions"][0], "window_count": 0},
                                             _decl()["revisions"][1], _decl()["revisions"][2]]),
    }
    summary: dict[str, Any] = {}
    for name, document in mutations.items():
        root, out, run = _make_root(base, f"malformed_{name}", document)
        _write(root / "synthetic-corpus.json", {"schema_version": "junk"})
        rc, stdout, payload = _run_with_spies("inventory", root, out, run)
        expect(payload.get("declaration_error"), f"{name}: declaration error not recorded")
        summary[name] = {"rc": rc, "error": payload.get("declaration_error")}
    RESULTS["negative2_malformed_declarations"] = summary


def case_refusal_never_raises(base: pathlib.Path) -> None:
    """authorized_local_refusal must never raise, even for a directory/garbage."""
    import gate0.execution as execution

    root, out, run = _make_root(base, "garbage", _decl())
    (root / "authorized-corpus.json").unlink()
    (root / "authorized-corpus.json").mkdir()
    payload = execution.authorized_local_refusal(stage="inventory", input_root=root)
    expect(payload["status"] == "BLOCKED_PREREQUISITE", "dir declaration: not blocked")
    expect(payload["declaration_error"], "dir declaration: no error")
    missing = execution.authorized_local_refusal(stage="inventory", input_root=base / "nope")
    expect(missing["status"] == "BLOCKED_PREREQUISITE", "missing declaration: not blocked")
    RESULTS["negative2_refusal_never_raises"] = {
        "directory": payload["declaration_error"], "missing": missing["declaration_error"],
    }


def main() -> None:
    base = pathlib.Path(tempfile.mkdtemp(prefix="r1-neg-", dir="/tmp"))
    try:
        case_valid_declaration(base)
        case_mixed_root(base)
        case_execute_stage_direct(base)
        case_forged(base)
        case_malformed(base)
        case_refusal_never_raises(base)
    finally:
        RESULTS["tmp_root"] = str(base)
        print(json.dumps(RESULTS, indent=2, sort_keys=True))
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main()
