"""Argument definitions shared by VIP discovery commands."""

from __future__ import annotations

import argparse
from typing import Any


def _add_analyze_local_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the ``analyze-local`` subcommand and its arguments."""
    analyze = subparsers.add_parser("analyze-local", help="analyze one generated synthetic video with one text query")
    analyze.add_argument("--source", required=True, help="generated synthetic source path")
    analyze.add_argument("--query", required=True, help="one natural-language text query")
    analyze.add_argument("--index-root", required=True, help="local persistent semantic index root")
    analyze.add_argument("--output-root", required=True, help="existing output directory for report and probe evidence")
    analyze.add_argument("--attempt-id", required=True)
    analyze.add_argument("--source-revision-id", required=True, help="explicit synthetic source revision identity")
    analyze.add_argument("--report-path", required=True, help="new report path inside output root")
    analyze.add_argument("--top-k", type=_positive_int, default=5)
    analyze.add_argument("--selected-stream-index", type=int, default=None)
    analyze.add_argument("--fake-embedder", action="store_true", help="required: deterministic synthetic embeddings only")
    analyze.add_argument("--real-mode", action="store_true", help="run with authorized real local source and runtime")
    analyze.add_argument("--provenance", default=None, help="explicit synthetic-only fixture grant JSON")
    analyze.add_argument("--authorization", "--pilot-authorization", dest="authorization", default=None,
                         help="exact owner authorization artifact (required for real mode)")
    analyze.add_argument("--model-root", default=None)
    analyze.add_argument("--model-identity", default=None)
    analyze.add_argument("--model-revision", default=None)
    analyze.add_argument("--weights-sha256", default=None)
    analyze.add_argument("--source-snapshot-root", default=None)
    analyze.add_argument("--max-source-bytes", type=int, default=None)
    analyze.add_argument("--max-store-bytes", type=int, default=None)
    analyze.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    analyze.add_argument("--ffprobe-executable", required=True, help="explicit local ffprobe executable path")



def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vip-fvs")
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_analyze_local_subparser(subparsers)
    _add_run_subparser(subparsers)
    _add_index_local_subparser(subparsers)
    _add_index_multi_subparser(subparsers)
    _add_source_select_subparser(subparsers)
    _add_query_local_subparser(subparsers)
    _add_query_multi_subparser(subparsers)
    _add_query_video_subparser(subparsers)
    query_v2 = subparsers.add_parser("query-video-v2", help="query the explicitly selected supervised local V2 session")
    query_v2.add_argument("--query", required=True)
    query_v2.add_argument("--top-k", type=_positive_int, default=10)
    from .local_v2_session import add_local_v2_startup_arguments
    add_local_v2_startup_arguments(query_v2)
    _add_search_by_image_subparser(subparsers)
    _add_search_by_video_subparser(subparsers)
    _add_inspect_visual_evidence_subparser(subparsers)
    _add_prepare_real_subparser(subparsers)
    _add_resume_real_subparser(subparsers)
    _add_preview_real_subparser(subparsers)
    _add_preview_fixture_subparser(subparsers)
    _add_personal_local_subparsers(subparsers)
    return parser



def _add_personal_local_subparsers(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    preview = subparsers.add_parser(
        "personal-local-preview", help="preview an independently pinned prepared workload without model construction",
    )
    preview.add_argument("--workload", required=True)
    preview.add_argument("--workload-sha256", required=True)
    preview.add_argument("--pts-timebase-sha256", required=True)
    preview.add_argument("--artifact-root", required=True)
    preview.add_argument("--startup", required=True)
    preview.add_argument("--startup-sha256", required=True)
    preview.add_argument("--query", required=True)
    preview.add_argument("--top-k", type=_positive_int, default=5)
    preview.add_argument("--preview-id", required=True)
    preview.add_argument("--output", required=True, help="new preview record path; existing files are preserved")

    prepare_authorization = subparsers.add_parser(
        "personal-local-prepare-authorization",
        help="prepare one stable delegated authorization record for an exact preview and attempt",
    )
    prepare_authorization.add_argument("--preview", required=True)
    prepare_authorization.add_argument("--preview-sha256", required=True)
    prepare_authorization.add_argument("--attempt-id", required=True)
    prepare_authorization.add_argument("--authorization-reference", required=True)
    prepare_authorization.add_argument("--output", required=True,
                                       help="new authorization record path; existing files are preserved")

    for name, help_text in (
        ("personal-local-run", "confirm and execute one bounded BUILD then its preview-pinned query"),
        ("personal-local-query", "start a new bounded BUILD then execute its preview-pinned query"),
    ):
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument("--workload", required=True)
        command.add_argument("--artifact-root", required=True)
        command.add_argument("--pts-timebase-sha256", required=True)
        command.add_argument("--startup", required=True)
        command.add_argument("--startup-sha256", required=True)
        command.add_argument("--preview", required=True)
        command.add_argument("--preview-sha256", required=True)
        command.add_argument("--direct-modality-identity", required=True)
        command.add_argument("--attempt-id", default=None)
        command.add_argument("--delegated-authorization-record", default=None,
                             help="independently prepared, one-attempt delegated authorization record")
        command.add_argument("--delegated-authorization-sha256", default=None,
                             help="expected digest of the prepared delegated authorization record")

    persistent = subparsers.add_parser(
        "personal-local-search", help="query one completed sealed Personal Local generation without rebuilding it",
    )
    persistent.add_argument("--startup", required=True)
    persistent.add_argument("--startup-sha256", required=True)
    persistent.add_argument("--completion", required=True)
    persistent.add_argument("--completion-sha256", required=True)
    persistent.add_argument("--authorization", required=True)
    persistent.add_argument("--authorization-sha256", required=True)
    persistent.add_argument("--direct-modality-identity", required=True)
    persistent.add_argument("--query", required=True)

    prepare_search = subparsers.add_parser(
        "personal-local-search-prepare-authorization",
        help="prepare one write-once delegated query authorization record",
    )
    for name in ("authorization-reference", "authorization-id", "query-attempt-id", "generation-id",
                 "revision-id", "attempt-id", "startup-sha256", "reservation-sha256", "completion-sha256",
                 "artifact-inventory-sha256", "runtime-identity", "model-identity", "query", "expires-at", "output"):
        prepare_search.add_argument(f"--{name}", required=True)
    prepare_search.add_argument("--top-k", type=_positive_int, required=True)
    prepare_search.add_argument("--max-wall-clock-seconds", type=float, required=True)
    prepare_search.add_argument("--max-rss-bytes", type=_positive_int, required=True)
    prepare_search.add_argument("--max-mps-driver-bytes", type=_positive_int, required=True)
    prepare_search.add_argument("--max-temp-bytes", type=_positive_int, required=True)



def _add_run_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    run = subparsers.add_parser("run", help="run one local/synthetic slice")
    run.add_argument("--source", required=True, help="local source path")
    run.add_argument("--query", required=True, help="natural-language query")
    run.add_argument("--index-root", required=True, help="local index root")
    run.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
    run.add_argument("--scenario", default="cfr_4s_shape")
    run.add_argument("--run-dir", default=None)
    run.add_argument("--pilot-authorization", default=None,
                     help="exact owner authorization artifact (required for real mode)")
    run.add_argument("--model-root", default=None)
    run.add_argument("--model-identity", default=None)
    run.add_argument("--model-revision", default=None)
    run.add_argument("--weights-sha256", default=None)
    run.add_argument("--source-snapshot-root", default=None)
    run.add_argument("--max-source-bytes", type=int, default=None)
    run.add_argument("--max-store-bytes", type=int, default=None)
    run.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    _add_synthetic_admission_arguments(run)



def _add_index_local_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    index_local = subparsers.add_parser("index-local", help="index one explicitly local source")
    index_local.add_argument("--source", required=True, help="local source path")
    index_local.add_argument("--index-root", required=True, help="local semantic index root")
    index_local.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
    index_local.add_argument("--model-profile-json", default=None,
                             help="closed profile identity for an explicitly fake synthetic run")
    index_local.add_argument("--pilot-authorization", default=None,
                             help="exact owner authorization artifact (required for real mode)")
    index_local.add_argument("--output-root", default=None,
                             help="authorization-bound local output root (required for real mode)")
    index_local.add_argument("--model-root", default=None)
    index_local.add_argument("--model-identity", default=None)
    index_local.add_argument("--model-revision", default=None)
    index_local.add_argument("--weights-sha256", default=None)
    index_local.add_argument("--source-snapshot-root", default=None)
    index_local.add_argument("--max-source-bytes", type=int, default=None)
    index_local.add_argument("--max-store-bytes", type=int, default=None)
    index_local.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    _add_synthetic_admission_arguments(index_local)



def _add_index_multi_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    index_multi = subparsers.add_parser(
        "index-multi", help="index a bound multi-source manifest (synthetic mode only)"
    )
    index_multi.add_argument("--manifest", required=True, help="canonical multi-source manifest JSON")
    index_multi.add_argument("--index-root", required=True, help="local semantic index root")
    index_multi.add_argument("--fake-embedder", action="store_true",
                             help="use deterministic test embeddings; required for this command")
    index_multi.add_argument("--model-profile-json", default=None,
                             help="closed SigLIP profile identity for the synthetic run")
    index_multi.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    _add_synthetic_admission_arguments(index_multi)



def _add_source_select_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    source_select = subparsers.add_parser(
        "source-select", help="record literal source locators without inspecting them"
    )
    source_select.add_argument(
        "--source", action="append", nargs=2, required=True, metavar=("ROOT", "RELATIVE"),
        help="one literal root and relative locator pair; repeat to add a source",
    )
    source_select.add_argument("--output", required=True, help="new local proposal JSON path")



def _add_query_local_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    query_local = subparsers.add_parser("query-local", help="query an existing local semantic generation")
    query_local.add_argument("--query", default=None, help="natural-language query (required for text modality)")
    _add_query_modality_arguments(query_local)
    query_local.add_argument("--index-root", required=True, help="local semantic index root")
    query_local.add_argument("--top-k", type=_positive_int, default=5)
    query_local.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
    query_local.add_argument("--model-profile-json", default=None,
                             help="closed profile identity for an explicitly fake synthetic query")
    query_local.add_argument("--retrieval-authorization", default=None,
                             help="exact owner retrieval authorization artifact (vip_fvs.retrieval_authorization.v1)")
    query_local.add_argument("--pilot-authorization", default=None,
                             help="versioned retrieval authorization dispatch during migration; BUILD pilot tokens are refused")
    query_local.add_argument("--output-root", default=None,
                             help="authorization-bound local output root")
    query_local.add_argument("--model-root", default=None)
    query_local.add_argument("--model-identity", default=None)
    query_local.add_argument("--model-revision", default=None)
    query_local.add_argument("--weights-sha256", default=None)
    query_local.add_argument("--device", default="cpu", choices=["cpu", "mps"])



def _add_query_multi_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    query_multi = subparsers.add_parser("query-multi", aliases=["similar-multi"], help="query an existing multi-source generation")
    query_multi.add_argument("--manifest", required=True, help="persisted multi-source manifest JSON")
    query_multi.add_argument("--query", default=None, help="natural-language query (required for text modality)")
    _add_query_modality_arguments(query_multi)
    query_multi.add_argument("--index-root", required=True, help="existing local semantic index root")
    query_multi.add_argument("--top-k", type=_positive_int, default=5)
    query_multi.add_argument("--seed-top-k", type=_positive_int, default=5)
    query_multi.add_argument("--seed-rank", type=_positive_int, default=1)
    query_multi.add_argument("--mode", choices=("moment", "video"), default="moment")
    query_multi.add_argument("--codec", default=None)
    query_multi.add_argument("--min-width", type=_positive_int, default=None)
    query_multi.add_argument("--max-width", type=_positive_int, default=None)
    query_multi.add_argument("--min-height", type=_positive_int, default=None)
    query_multi.add_argument("--max-height", type=_positive_int, default=None)
    query_multi.add_argument("--stream-index", type=_nonnegative_int, default=None)
    query_multi.add_argument("--expand-terminology", action="store_true",
                             help="add deterministic canonical aliases and fuse the exact query results")
    query_multi.add_argument("--hybrid", action="store_true",
                             help="run trusted hybrid dense + FTS5 lexical retrieval (requires startup-bound metadata snapshot)")
    query_multi.add_argument("--hybrid-config-json", default=None,
                             help="explicit trusted hybrid point metadata snapshot config")
    query_multi.add_argument("--per-query-top-k", type=_positive_int, default=5,
                             help="candidate bound for each terminology query")
    query_multi.add_argument(
        "--response-version", choices=("legacy", "discovery-v1"), default="legacy",
        help="select the path-free bounded discovery response; legacy remains the default",
    )
    query_multi.add_argument("--fake-embedder", action="store_true", help="use deterministic test embeddings")
    query_multi.add_argument("--model-profile-json", default=None,
                             help="closed profile identity for an explicitly fake synthetic query")
    query_multi.add_argument("--retrieval-authorization", default=None,
                             help="exact owner retrieval authorization artifact (vip_fvs.retrieval_authorization.v1)")
    query_multi.add_argument("--pilot-authorization", default=None,
                             help="versioned retrieval authorization dispatch during migration; BUILD pilot tokens are refused")
    query_multi.add_argument("--model-root", default=None)
    query_multi.add_argument("--model-identity", default=None)
    query_multi.add_argument("--model-revision", default=None)
    query_multi.add_argument("--weights-sha256", default=None)
    query_multi.add_argument("--real-eg2-model-root", default=None)
    query_multi.add_argument("--real-eg2-receipt-json", default=None)
    query_multi.add_argument("--expected-real-eg2-receipt-sha256", default=None)
    query_multi.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    query_multi.add_argument(
        "--attribute-verified-occurrences",
        action="store_true",
        default=False,
        help="opt into 6-way provenance-verified multi-occurrence attribution",
    )
    query_multi.add_argument(
        "--source-manifest-json",
        action="append",
        default=[],
        help="optional Gate-0 source_manifest.json path for verified v1 occurrence_id recovery",
    )



def _add_query_video_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    query_video = subparsers.add_parser(
        "query-video", help="query an admitted ordered-video generation (explicit synthetic profile only)"
    )
    query_video.add_argument("--query", required=True, help="natural-language text query")
    query_video.add_argument("--index-root", required=True, help="local admitted video index root")
    query_video.add_argument("--generation-id", required=True)
    query_video.add_argument("--revision-id", required=True)
    query_video.add_argument("--admission-receipt-sha256", required=True)
    query_video.add_argument(
        "--runtime-profile", required=True,
        choices=("vip07-query-video-synthetic-v1", "vip07-real-eg2-video-v1",
                 "vip07-real-eg2-video-direct-modality-v2"),
        help="select the explicit ordered-video query profile",
    )
    query_video.add_argument("--top-k", type=_positive_int, default=10)
    # Accepted only so an explicitly empty real-model configuration cannot be
    # silently ignored when the synthetic profile is selected.
    query_video.add_argument("--model-root", default=None)
    query_video.add_argument("--model-identity", default=None)
    query_video.add_argument("--model-revision", default=None)
    query_video.add_argument("--weights-sha256", default=None)
    query_video.add_argument("--pilot-authorization", default=None)
    query_video.add_argument("--output-root", default=None)
    query_video.add_argument("--real-eg2-model-root", default=None)
    query_video.add_argument("--real-eg2-receipt-json", default=None)
    query_video.add_argument("--expected-real-eg2-receipt-sha256", default=None)
    query_video.add_argument("--real-eg2-precall-binding-json", default=None)
    query_video.add_argument("--expected-real-eg2-precall-binding-sha256", default=None)



def _add_search_by_image_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    command = subparsers.add_parser(
        "search-by-image", help="search POINT using a server-registered image reference"
    )
    command.add_argument("--reference-id", required=True)
    command.add_argument("--top-k", type=_positive_int, default=10)



def _add_search_by_video_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    command = subparsers.add_parser(
        "search-by-video", help="search VIDEO_WINDOW using a server-registered video reference"
    )
    command.add_argument("--reference-id", required=True)
    command.add_argument("--top-k", type=_video_reference_top_k, default=10)



def _video_reference_top_k(value: str) -> int:
    top_k = _positive_int(value)
    if top_k > 100:
        raise argparse.ArgumentTypeError("must be at most 100")
    return top_k



def _add_inspect_visual_evidence_subparser(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    inspect_vis = subparsers.add_parser(
        "inspect-visual-evidence",
        help="inspect bounded candidate-bound native-PTS visual evidence",
    )
    inspect_vis.add_argument("--visual-rag-config-json", required=True)
    inspect_vis.add_argument("--candidates-json", required=True)
    inspect_vis.add_argument("--include-images", action="store_true", default=False)
    inspect_vis.add_argument("--request-source-context-preview", default=None)



def _add_prepare_real_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    prepare = subparsers.add_parser("prepare-real", help="prepare one explicitly local REAL source")
    prepare.add_argument("--source", required=True)
    prepare.add_argument("--query", required=True)
    prepare.add_argument("--index-root", required=True)
    prepare.add_argument("--output-root", required=True)
    prepare.add_argument("--run-dir", required=True)
    prepare.add_argument("--source-revision-id", required=True)
    prepare.add_argument("--attempt-id", required=True)
    prepare.add_argument("--pilot-authorization", required=True)
    prepare.add_argument("--model-root", required=True)
    prepare.add_argument("--model-identity", required=True)
    prepare.add_argument("--model-revision", required=True)
    prepare.add_argument("--weights-sha256", required=True)
    prepare.add_argument("--selected-stream-index", type=int, default=None)
    prepare.add_argument("--probe-executable", required=True)
    prepare.add_argument(
        "--allow-unbounded-local-pilot",
        action="store_true",
        help=("disable only the FFprobe elapsed-time limit for this authorized local preparation; "
              "launch in an interactive foreground terminal without an enclosing timeout; "
              "cancel manually with Ctrl-C"),
    )
    prepare.add_argument("--source-snapshot-root", required=True)
    prepare.add_argument("--preverified-snapshot-id", default=None,
                         help="reuse an existing snapshot ID after verifying its manifest and bytes")
    prepare.add_argument("--max-source-bytes", type=int, required=True)
    prepare.add_argument("--max-store-bytes", type=int, required=True)
    prepare.add_argument("--device", default="cpu", choices=["cpu", "mps"])
    _add_synthetic_admission_arguments(prepare)



def _add_resume_real_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    resume = subparsers.add_parser("resume-real", help="resume a sealed REAL editorial decision")
    resume.add_argument("--bundle", required=True)
    resume.add_argument("--decision", required=True)
    resume.add_argument("--output-root", required=True)
    resume.add_argument("--run-id", required=True)
    resume.add_argument("--attempt-id", required=True)
    resume.add_argument("--plan-id", default=None)
    resume.add_argument("--plan-revision", type=int, default=1)



def _add_preview_real_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    preview = subparsers.add_parser("preview-real", help="materialize one authorized local REAL preview")
    preview.add_argument("--plan", required=True, help="sealed REAL plan JSON")
    preview.add_argument("--authorization", "--preview-authorization", required=True, help="exact preview authorization JSON")
    preview.add_argument("--source", required=True, help="local source path")
    preview.add_argument("--output-root", required=True, help="authorized preview output root")
    preview.add_argument("--ffprobe-executable", "--ffprobe", required=True)
    preview.add_argument("--ffmpeg-executable", "--ffmpeg", required=True)
    preview.add_argument("--run-id", required=True)
    preview.add_argument("--attempt-id", required=True)
    preview.add_argument("--receipt-path", default=None)
    _add_synthetic_admission_arguments(preview)



def _add_preview_fixture_subparser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    fixture = subparsers.add_parser("preview-fixture", help="run one generated-synthetic fixture preview chain")
    fixture.add_argument("--source", required=True, help="local generated synthetic source path")
    fixture.add_argument("--provenance", required=True, help="generated-media provenance sidecar JSON")
    fixture.add_argument("--output-root", required=True, help="fixture preview output root")
    fixture.add_argument("--ffprobe-executable", "--ffprobe", required=True)
    fixture.add_argument("--ffmpeg-executable", "--ffmpeg", required=True)
    fixture.add_argument("--run-id", required=True)
    fixture.add_argument("--attempt-id", required=True)
    fixture.add_argument("--receipt-path", default=None)
    # Real-model/pilot inputs are declared only so this fixture command can refuse them.
    fixture.add_argument("--pilot-authorization", default=None)
    fixture.add_argument("--model-root", default=None)
    fixture.add_argument("--model-identity", default=None)
    fixture.add_argument("--model-revision", default=None)
    fixture.add_argument("--weights-sha256", default=None)
    fixture.add_argument("--source-snapshot-root", default=None)
    fixture.add_argument("--max-source-bytes", type=int, default=None)
    fixture.add_argument("--max-store-bytes", type=int, default=None)
    fixture.add_argument("--device", default=None)
    fixture.add_argument("--fake-embedder", action="store_true", default=False)



def _add_query_modality_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the closed query envelope inputs to read-only query commands."""
    parser.add_argument("--modality", choices=("text", "image-reference", "video-reference"),
                        default="text", help="query input modality")
    parser.add_argument("--reference-id", default=None, help="opaque query reference identifier")
    parser.add_argument("--provenance-ref", default=None, help="reference provenance record")
    parser.add_argument("--source-revision-ref", default=None, help="referenced source revision")
    parser.add_argument("--interval-start-seconds", type=float, default=None,
                        help="optional coarse reference interval start; not a source timestamp")
    parser.add_argument("--interval-end-seconds", type=float, default=None,
                        help="optional coarse reference interval end; not a source timestamp")



def _add_synthetic_admission_arguments(parser: argparse.ArgumentParser) -> None:
    """Expose opt-in P1 synthetic attestations and their source bindings."""
    parser.add_argument("--synthetic-attestation", action="append", default=None,
                        help="P1 synthetic attestation JSON (repeat once per candidate)")
    parser.add_argument("--synthetic-binding", action="append", default=None,
                        help="JSON AdmissionBinding record matching each attestation")



def _positive_int(value: str) -> int:
    """Parse a bounded positive count used by read-only query requests."""
    parsed = int(value)
    if parsed < 1 or parsed > 1000:
        raise argparse.ArgumentTypeError("must be between 1 and 1000")
    return parsed



def _nonnegative_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0 or parsed > 1000:
        raise argparse.ArgumentTypeError("must be between 0 and 1000")
    return parsed


def _pilot_inputs(args: Any):
    fields = (
        "model_root", "model_identity", "model_revision", "weights_sha256",
        "pilot_authorization", "retrieval_authorization", "output_root",
    )
    return tuple(getattr(args, field, None) for field in fields)


def validate_video_profile(args: Any, profile_name: str | None, config: Any) -> None:
    if any(value is not None for value in _pilot_inputs(args)):
        raise ValueError("VIDEO_QUERY_SYNTHETIC_REAL_INPUTS_AMBIGUOUS")
    if profile_name in {"vip07-real-eg2-video-v1", "vip07-real-eg2-video-direct-modality-v2"}:
        if config is None:
            raise ValueError("REAL_EG2_STARTUP_FLAGS_INCOMPLETE")
        return
    _require_synthetic_video(profile_name, config)


def _require_synthetic_video(profile_name, config) -> None:
    if config is not None:
        raise ValueError("VIDEO_QUERY_SYNTHETIC_REAL_INPUTS_AMBIGUOUS")
    if profile_name != "vip07-query-video-synthetic-v1":
        raise ValueError("VIDEO_QUERY_SYNTHETIC_PROFILE_REQUIRED")


def validate_point_profile(args: Any, profile_path, config: Any) -> None:
    if config is not None:
        _reject_mixed_profile(args, profile_path)
        return
    if profile_path and not args.fake_embedder:
        raise ValueError("MODEL_PROFILE_JSON_REQUIRES_EXPLICIT_FAKE_MODE")
    if args.fake_embedder and any(_pilot_inputs(args)):
        raise ValueError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")


def _reject_mixed_profile(args: Any, profile_path) -> None:
    if any((args.fake_embedder, profile_path, *_pilot_inputs(args))):
        raise ValueError("FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS")
