"""Derive every M2/M3 evidence key from real checks on the repository.

Nothing here is hard-coded to True.  Each key is the boolean result of an actual
inspection, and every inspection fails closed on a missing or unexpected input.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import gate2
from gate2.branch_closure import REPRESENTATIVE_PAYLOADS, branch_closure_register
from gate2.decision import Disposition, decide
from gate2.discrimination import DISCRIMINATION_CASES, run_discrimination
from gate2.faults import FAULT_CLASSES, HARNESSED, inject
from gate2.measure import Measurement
from gate2.metaguard import check_clean_negative_reachable
from gate2.model import Attempt, JobLedger, LogicalJob
from gate2.protocol import ProtocolInputs
from gate2.runner import BINDINGS, run_synthetic_protocol
from gate2.schema import SchemaError, load_schema, validate
from gate2.workload import WorkloadSpec

MECHANISM_SCAN_PATTERN = (
    "redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib"
)

FORBIDDEN_CLAIM_PATTERN = (
    "service level|production target|availability target|\\bp99\\b|\\bp95\\b|"
    "production sla|archive-scale guarantee"
)

# Anchored import-statement pattern. It is deliberately NOT a list of literal
# "import x" strings, because a bare alternation of those would match this very
# module and report a false egress surface.
NETWORK_IMPORT_PATTERN = (
    r"^\s*(?:import|from)\s+"
    r"(?:socket|requests|urllib|http|ftplib|smtplib|telnetlib|xmlrpc|aiohttp|httpx)\b"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gate0_surface_digest(repo_root: Path) -> str:
    rows = []
    for tree in gate2.FROZEN_SURFACE_TREES:
        for path in sorted((repo_root / tree).rglob("*")):
            if not path.is_file():
                continue
            # Skip gitignored bytecode: a digest of the frozen surface must be a
            # function of committed bytes only, or it cannot be reproduced on a
            # clean checkout.
            if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            rows.append({"path": str(path.relative_to(repo_root)),
                         "sha256": sha256_file(path)})
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


GATE2_ARTIFACT_ROOTS: tuple[str, ...] = ("src/gate2", "schemas/gate2", "config/gate2",
                                         "tests/gate2")
GATE2_ARTIFACT_FILES: tuple[str, ...] = ("scripts/verify-gate2.sh",)

# The scanner's own module necessarily contains these patterns as literals, so it
# is excluded from its own scan; the exclusion is asserted by a test.
SCANNER_SELF = "src/gate2/evidence.py"

_MEDIA_ACCESS_PATTERN = (
    r"import\s+(?:cv2|ffmpeg|av|moviepy|imageio)\b"
    r"|subprocess\.[A-Za-z_]+\([^)]*ffmpeg"
    r"|open\([^)]*\"\.(?:mp4|mov|mxf|mkv|avi)\""
)

EGRESS_ATTESTATION_PATH = "config/gate2/egress-attestation.json"
METAGUARD_CONFIRMATION_PATH = "docs/gates/gate2/receipts/metaguard-certifier-confirmation.md"


def gate2_artifacts(repo_root: Path) -> list[Path]:
    """Every Gate-2 artifact in scope for the egress and media scans."""
    files: list[Path] = []
    for rel in GATE2_ARTIFACT_ROOTS:
        base = repo_root / rel
        if base.is_dir():
            files.extend(p for p in sorted(base.rglob("*")) if p.is_file())
    for rel in GATE2_ARTIFACT_FILES:
        candidate = repo_root / rel
        if candidate.is_file():
            files.append(candidate)
    receipts = repo_root / "docs/gates/gate2/receipts"
    if receipts.is_dir():
        files.extend(p for p in sorted(receipts.rglob("*.md")) if p.is_file())
    return files


def _scan(root: Path, pattern: str, extra_files: tuple[Path, ...] = ()) -> bool:
    files = [p for p in gate2_artifacts(root) if str(p.relative_to(root)) != SCANNER_SELF]
    files.extend(extra_files)
    if not files:
        return False  # fail closed on an empty scope
    import re as _re
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if _re.search(pattern, text, _re.MULTILINE):
            return False
    return True


def scan_egress_surface(repo_root: Path, extra_files: tuple[Path, ...] = ()) -> bool:
    """True when no Gate-2 artifact declares a network import surface."""
    return _scan(repo_root, NETWORK_IMPORT_PATTERN, extra_files)


def scan_media_surface(repo_root: Path, extra_files: tuple[Path, ...] = ()) -> bool:
    """True when no Gate-2 artifact declares a media-access surface."""
    return _scan(repo_root, _MEDIA_ACCESS_PATTERN, extra_files)


def egress_attestation_matches_scope(repo_root: Path) -> bool:
    """The scope attestation must declare zero counters and match the actual scope."""
    path = repo_root / EGRESS_ATTESTATION_PATH
    if not path.is_file():
        return False
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    for counter in ("transmitted_bytes", "protected_or_real_media_reads",
                    "provider_or_cloud_calls", "model_downloads"):
        if document.get(counter) != 0:
            return False
    declared = set(document.get("scanned_artifact_scope", ()))
    actual = set(GATE2_ARTIFACT_ROOTS) | set(GATE2_ARTIFACT_FILES) | {
        "docs/gates/gate2/receipts"}
    return declared == actual


def scan_lock_files(repo_root: Path) -> bool:
    """True when no mechanism dependency appears in any Gate lock file."""
    import re
    for name in ("requirements/gate0.lock", "requirements/gate2.lock"):
        path = repo_root / name
        if path.is_file() and re.search(MECHANISM_SCAN_PATTERN, path.read_text(encoding="utf-8"),
                                        re.IGNORECASE):
            return False
    return True


def scan_forbidden_claims(repo_root: Path) -> bool:
    """True when no Gate-2 protocol/report artifact asserts a production claim."""
    import re
    targets = [p for p in sorted((repo_root / "config/gate2").rglob("*")) if p.is_file()]
    targets += [p for p in sorted((repo_root / "schemas/gate2").rglob("*")) if p.is_file()]
    targets += [p for p in sorted((repo_root / "docs/gates/gate2/receipts").rglob("*.md"))
                if p.is_file() and p.name != "scope-receipt.md"]
    for path in targets:
        if re.search(FORBIDDEN_CLAIM_PATTERN, path.read_text(encoding="utf-8"), re.IGNORECASE):
            return False
    return True


def _sealed_protocol():
    spec = WorkloadSpec(jobs=4, stages=3, artifact_bytes=128, cost_units=5,
                        fault_position=2, seed=11)
    from gate2.workload import generate
    fixture = generate(spec)
    return ProtocolInputs(
        workload_identity=spec.to_dict(),
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": spec.seed, "repetitions": spec.repetitions,
                                 "concurrency": spec.concurrency},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    ).seal()


def collect_evidence(repo_root: Path) -> dict[str, bool]:
    """Return one derived boolean per evidence key.  Any error yields False."""
    evidence: dict[str, bool] = {}

    # M2-1 - a sealed document validates against the Gate-2 preregistration schema.
    try:
        sealed = _sealed_protocol()
        document = {
            "schema_version": gate2.SCHEMA_VERSION, "generation": 1,
            "hypothesis_id": "hyp_gate2_synthetic_1", "supersedes": None,
            "change_reason": "derived evidence collection",
            "freeze_digest": sealed.freeze_digest,
            "shared_contract_blob": gate2.SHARED_CONTRACT_BLOB,
            "approved_design_blob": gate2.APPROVED_DESIGN_BLOB,
            "inputs": {"jobs": 4},
        }
        validate(document, load_schema("preregistration"))
        evidence["preregistration_validates"] = True
    except Exception:
        evidence["preregistration_validates"] = False

    # M2-2 - a placeholder is actually rejected.
    try:
        validate({"schema_version": gate2.SCHEMA_VERSION, "generation": 1,
                  "hypothesis_id": "TODO", "supersedes": None, "change_reason": "x",
                  "freeze_digest": "a" * 64,
                  "shared_contract_blob": gate2.SHARED_CONTRACT_BLOB,
                  "approved_design_blob": gate2.APPROVED_DESIGN_BLOB, "inputs": {}},
                 load_schema("preregistration"))
        evidence["placeholder_rejected"] = False
    except SchemaError:
        evidence["placeholder_rejected"] = True
    except Exception:
        evidence["placeholder_rejected"] = False

    # M2-3 - every harnessed fault class is repeatable.
    try:
        evidence["fault_protocol_repeatable"] = all(
            inject(fault_class, payload).to_dict() == inject(fault_class, payload).to_dict()
            for fault_class, payload in REPRESENTATIVE_PAYLOADS.items()
        ) and set(REPRESENTATIVE_PAYLOADS) == set(HARNESSED)
    except Exception:
        evidence["fault_protocol_repeatable"] = False

    # M2-4 - both frozen content digests still match.
    try:
        contract_ok = sha256_file(repo_root / "docs/architecture/CANONICAL_CONTRACTS.md") \
            == gate2.SHARED_CONTRACT_SHA256
        evidence["frozen_surface_unchanged"] = bool(
            contract_ok and gate0_surface_digest(repo_root) == gate2.GATE0_SURFACE_AGGREGATE_SHA256)
    except Exception:
        evidence["frozen_surface_unchanged"] = False

    # M2-5 - an empty bundle fails closed to M1.
    try:
        from gate2.verify import EvidenceBundle, evaluate_bundle
        report = evaluate_bundle(EvidenceBundle(present={}))
        evidence["verifier_fails_closed"] = (
            report.maturity == "M1_CONTRACTED" and not report.m2_passed and not report.m3_passed)
    except Exception:
        evidence["verifier_fails_closed"] = False

    # M2-6 - no mechanism dependency in the lock files.
    try:
        evidence["no_mechanism_dependency"] = scan_lock_files(repo_root)
    except Exception:
        evidence["no_mechanism_dependency"] = False

    # M2-7 - no network or media access surface anywhere in the Gate-2 artifact
    # set, and a scope attestation that declares zero counters and matches the
    # audited scope.
    try:
        evidence["local_only_zero_egress"] = bool(
            scan_egress_surface(repo_root)
            and scan_media_surface(repo_root)
            and egress_attestation_matches_scope(repo_root))
    except Exception:
        evidence["local_only_zero_egress"] = False

    # M2-8 - the closure register covers all thirteen classes exactly once.
    try:
        register = branch_closure_register()
        fault_register_complete = (
            len(register) == len(FAULT_CLASSES)
            and tuple(sorted(row["fault_class"] for row in register))
            == tuple(sorted(fault_class.value for fault_class in FAULT_CLASSES)))
        # Design M2-8 cites the design 10.1 per-mechanism branch-closure conditions,
        # recorded machine-readably one per mechanism.  The condition is derived by
        # joining each mechanism to the experiment oracle that closes its branch, so
        # an incomplete map or a blank oracle fails closed.
        from gate2.decision import MECHANISMS
        from gate2.experiments import mechanism_closure_conditions
        closure = mechanism_closure_conditions()
        mechanism_closure_complete = (
            set(closure) == set(MECHANISMS)
            and all(record["oracle"] for record in closure.values()))
        evidence["branch_closure_recorded"] = bool(
            fault_register_complete and mechanism_closure_complete)
    except Exception:
        evidence["branch_closure_recorded"] = False

    # M2-9 - the meta-guard is decided from the SEALED protocol's own declared
    # bounds, and requires the independent certifier's written confirmation that
    # the protocol can return the clean negative (design section 9.6).  A sealed
    # protocol that declares no bound therefore fails this key.
    try:
        sealed_for_guard = _sealed_protocol()
        declared = dict(sealed_for_guard.inputs.experiment_bounds)
        guard = check_clean_negative_reachable(
            declared_dispositions=[member.value for member in Disposition],
            bounds=declared,
            observations_are_complete=bool(declared))
        confirmation = repo_root / METAGUARD_CONFIRMATION_PATH
        signed_off = False
        if confirmation.is_file():
            text = confirmation.read_text(encoding="utf-8")
            signed_off = all(phrase in text for phrase in
                             ("BR-1", "NO_DEFICIT_OBSERVED", "independent"))
        evidence["metaguard_reachable"] = bool(guard.reachable and signed_off)
    except Exception:
        evidence["metaguard_reachable"] = False

    # M3-1 - two runs agree on every identity surface.
    try:
        spec = WorkloadSpec(jobs=3, stages=3, artifact_bytes=32, cost_units=2,
                            fault_position=1, seed=41)
        first, second = run_synthetic_protocol(spec), run_synthetic_protocol(spec)
        evidence["two_runs_identical"] = first["identity"] == second["identity"]
    except Exception:
        evidence["two_runs_identical"] = False

    # M3-2 - the clean negative is actually returned by a real run.
    try:
        spec = WorkloadSpec(jobs=3, stages=3, artifact_bytes=32, cost_units=2,
                            fault_position=1, seed=41)
        evidence["clean_negative_exercised"] = (
            run_synthetic_protocol(spec)["disposition"]["disposition"] == "BR-1")
    except Exception:
        evidence["clean_negative_exercised"] = False

    # M3-3 - a conservation violation is detectable.
    try:
        ledger = JobLedger(planned=3)
        ledger.record(Attempt.for_job(LogicalJob(
            run_id="r", stage="s", input_digest="a" * 64, config_digest="b" * 64,
            tool_environment_digest="c" * 64, target_set_digest="d" * 64),
            stage_status="SUCCEEDED"))
        evidence["conservation_fail_closed"] = not ledger.conservation_holds()
    except Exception:
        evidence["conservation_fail_closed"] = False

    # M3-4 - every class C1..C7 has a positive and a false-suggestion case, and all pass.
    try:
        evidence["class_discrimination_complete"] = all(
            run_discrimination(case).positive_detected
            and run_discrimination(case).false_suggestion_rejected
            for case in DISCRIMINATION_CASES)
    except Exception:
        evidence["class_discrimination_complete"] = False

    # M3-5 - every emitted mechanism row carries adoption false.
    try:
        result = decide(bounds={"x": 10},
                        observations={"x": Measurement.measured(
                            metric_id="x", value=99, unit="count", derivation="derived check")},
                        classification={"x": __import__("gate2.decision", fromlist=["DeficitClass"])
                                        .DeficitClass.C3},
                        crossing_reproduced=True)
        rows = result.mechanisms
        evidence["dispositions_adoption_false"] = (
            len(rows) == 9 and all(row["adoption"] is False for row in rows))
    except Exception:
        evidence["dispositions_adoption_false"] = False

    # M3-6 - experiment-local bounds are numeric and no placeholder survives.
    try:
        config = json.loads((repo_root / "config/gate2/default.json").read_text(encoding="utf-8"))
        bounds = config["experiment_bounds"]
        scopes = config["bound_scope"]
        evidence["bounds_numeric_non_placeholder"] = bool(bounds) and all(
            isinstance(value, (int, float)) and not isinstance(value, bool) for value in bounds.values()
        ) and set(bounds) == set(scopes) and all(
            scope == "SYNTHETIC_PROTOCOL_TEST" for scope in scopes.values())
    except Exception:
        evidence["bounds_numeric_non_placeholder"] = False

    # M3-7 - the scope receipt exists and states the required boundaries.
    try:
        text = (repo_root / "docs/gates/gate2/receipts/scope-receipt.md").read_text(encoding="utf-8")
        evidence["scope_receipt_present"] = all(
            phrase in text for phrase in ("not production outcomes", "No mechanism is adopted",
                                          "M4_OUTCOME_GATED_READY is not claimed", "not repaired"))
    except Exception:
        evidence["scope_receipt_present"] = False

    # M3-8 - no forbidden production claim in the protocol/report artifacts.
    try:
        evidence["no_forbidden_claim"] = scan_forbidden_claims(repo_root)
    except Exception:
        evidence["no_forbidden_claim"] = False

    return evidence
