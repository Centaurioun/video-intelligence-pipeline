#!/usr/bin/env python3
"""Gate-3 selected-candidate STATIC CHECKERS (root-owned, Task 16/18 tooling).

Run evidence tooling for `run-20260914-gate3-selected-implementation-v1`. It lives in the run
directory on purpose: it is certification tooling for this run, not Gate-3 product code, so it does
not widen the selected branch's product scope.

Why it exists (root ruling R-04.f): lane L12 established that the repository has **no** Gate-3
placeholder/stale-reference tool, **no** Gate-3 digest-inventory verifier, and that
`scripts/verify-workspace.sh` cannot gate Gate-3 (it hard-asserts `branch == main` and forbids all of
`src/gate3/**`). Repository guidance (AGENTS.md rule 43) requires deterministic/static tooling to run
before another reviewer wave, so the root authors it here.

Usage:
    python3 gate3_static_checks.py --repo <worktree> --base <sha> [--check all]

Checks
------
placeholders  scan the changed Gate-3 surface for placeholder / unfinished text.
scope         fail if any changed path is outside the authorized scope, if Candidate-B namespace
              paths appear, or if the canonical shared contract changed.
blob          verify the canonical contract blob digest.
schemas       verify the twelve Appendix-A required-key sets, additionalProperties, titles, and that
              no schema invents a token (mirrors Appendix A.13's structural assertions).
inventory     recompute a recursive digest inventory of the load-bearing Gate-3 surface and report
              the entries the authoritative runner's top-level non-recursive glob omits.
suite         run the authoritative Python suite and the Gate-3 runner with the CORRECT invocation
              (PYTHONPATH=src), and report the false-GREEN verifier wrapper separately.

Exit code is 0 only when every selected check passes. A non-zero exit is a finding, not a failure of
the run: the root records the observed output either way.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

CANONICAL_CONTRACT_PATH = "docs/architecture/CANONICAL_CONTRACTS.md"
CANONICAL_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"

# Authorized write scope, from SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md section 2.
AUTHORIZED_PREFIXES = (
    "src/gate3/",
    "tests/gate3/",
    "schemas/gate3/",
    "docs/gates/gate3/",
    "docs/agent-runs/run-20260914-gate3-selected-implementation-v1/",
    # Gen-3 authority-protocol epoch. The mandated durable-evidence surface for this run
    # (repository AGENTS.md §24: "Persist detailed child work under
    # docs/agent-runs/<run_id>/lanes/<lane_id>.md ... commit it before handoff", and the main-agent
    # ledger is the same run's durable recovery surface). Authority: approved implementation plan
    # `c926195b19edea00171f1824299dbb9d4cbdde02` Task 26 ("Historical compat, AGENTS, inventory,
    # freeze preparation") + repository AGENTS.md §24. Nothing outside this epoch's own run
    # directory is thereby authorized.
    "docs/agent-runs/run-20260915-gate3-authority-protocol-v1/",
    "docs/superpowers/plans/2026-09-14-gate3-selected-candidate-",
    "docs/superpowers/specs/2026-09-14-gate3-selected-candidate-",
)
# Gate-3-specific scripts (authorization: "Gate-3-specific scripts/**").
AUTHORIZED_EXACT = {
    "scripts/run-gate3-suite.sh",
    "scripts/verify-gate3.py",
    "scripts/make-gate3-receipt.py",
}
# Candidate-B namespace is REJECT: it must never appear on the selected branch.
FORBIDDEN_PREFIXES = ("src/gate3_challenger_b/", "tests/gate3_challenger_b/")

PLACEHOLDER_TOKENS = ("TBD", "TODO", "FIXME", "XXX", "HACK", "PLACEHOLDER", "WIP", "LOREM")
SCANNED_SUFFIXES = (".py", ".sh", ".json", ".md")

EXPECTED_REQUIRED = {
    "ingress_candidate": {"assertion_id", "source_revision_id", "interval_id", "stream_index",
        "time_domain", "origin_description", "start", "end", "endpoint_semantics",
        "evidence_assertion_refs", "producer_attempt_id", "evidence_class", "producer_kind",
        "invocation_ref", "precision", "uncertainty", "assertion_status",
        "refinement_eligibility", "observation_group_key", "binding_eligible"},
    "prerevision": {"record_id", "occurrence_ref", "revision_resolution"},
    "refinement": {"refinement_id", "attempt_id", "source_revision_id", "source_content_digest",
        "stream_index", "evidence_class", "time_domain", "precision", "start_ticks", "end_ticks",
        "endpoint_semantics", "time_base", "method", "method_kind", "replay_availability",
        "produced_by_gate3_refinement_attempt"},
    "editorial_decision": {"decision_id", "principal_kind", "principal_ref",
        "decided_on_refinement", "decided_on_revision", "decision_class", "rationale",
        "options_considered"},
    "presentation_manifest": {"shown", "order", "visible_scores", "ordering_policy",
        "tie_break_policy", "scores_authority"},
    "edit_plan_revision": {"plan_id", "plan_revision", "digest", "placements", "pinned_refinements",
        "pinned_decisions", "source_revision_ids", "plan_scope"},
    "timeline_placement": {"placement_id", "plan_id", "plan_revision", "source_interval_ref",
        "editorial_decision_ref", "track", "order_index", "timeline_start_ticks",
        "timeline_end_ticks", "mapping_artifact_ref", "timeline_domain", "playback_speed",
        "transition"},
    "mapping_artifact": {"mapping_id", "artifact_type", "digest", "parents", "producer_attempt_id",
        "retention", "availability", "hop", "method", "mapping_form", "validated_sample",
        "residual", "reconstruction"},
    "qc_report": {"report_id", "artifact_id", "qc_scope", "edit_qc_status", "checks",
        "supporting_evidence_refs"},
    "verifier_attestation": {"attestation_id", "subject_assertion_refs", "verifier_entry_point_id",
        "verifier_attempt_id", "producing_entry_point_ids", "named_inputs", "named_input_digest",
        "method", "configuration_digest", "observed_result", "agreement",
        "independent_of_producer", "NOT_OBSERVED"},
    "fixture_attestation": {"fixture_id", "fixture_scope", "principal_kind", "production_eligible",
        "real_authority_eligible", "generated_from_recipe_ref", "recipe_digest", "oracle_refs",
        "NOT_OBSERVED"},
    "run_manifest": {"run_id", "attempt_id", "idempotency_key", "input_revision_refs",
        "policy_decision_refs", "profile_config_digests", "tool_runtime_observations",
        "output_artifact_digests", "failures"},
}

# Property-name sets declared by the frozen Appendix A.1-A.12 bodies (implementation plan lines
# 7761-8128). `check_properties` compares these against each schema's `properties` keys, which is the
# fine completeness gate for FR-10's restoration.
EXPECTED_PROPERTIES = {
    "ingress_candidate": {"assertion_id", "source_revision_id", "interval_id", "stream_index",
        "time_domain", "time_base_or_rate", "mapping_artifact_ref", "origin_description",
        "evidence_assertion_refs", "producer_attempt_id", "start", "end", "endpoint_semantics",
        "evidence_class", "producer_kind", "invocation_ref", "config_digest", "precision",
        "uncertainty", "input_coverage", "provider_status", "assertion_status",
        "refinement_eligibility", "observation_group_key", "binding_eligible", "original_claim",
        "invocation_provenance", "asserts_policy_authorization"},
    "prerevision": {"record_id", "occurrence_ref", "revision_resolution", "interval",
        "source_revision_id", "supersedes", "superseded_by"},
    "refinement": {"refinement_id", "attempt_id", "source_revision_id", "source_content_digest",
        "stream_index", "evidence_class", "time_domain", "precision", "start_ticks", "end_ticks",
        "endpoint_semantics", "end_is_stream_tail", "time_base", "method", "frame_ordinal_basis",
        "produced_by_gate3_refinement_attempt", "method_kind", "replay_availability", "uncertainty",
        "validation_results", "supersedes", "superseded_by"},
    "editorial_decision": {"decision_id", "principal_kind", "principal_ref", "decided_on_refinement",
        "decided_on_revision", "decision_class", "rationale", "options_considered",
        "presentation_manifest_ref", "accepted_sub_interval_ref", "requested_modification",
        "fixture_scope", "decision_wall_clock_utc", "supersedes", "superseded_by"},
    "presentation_manifest": {"manifest_id", "shown", "order", "visible_scores", "ordering_policy",
        "tie_break_policy", "scores_authority", "derived_evidence_class"},
    "edit_plan_revision": {"plan_id", "plan_revision", "digest", "plan_scope",
        "real_authority_eligible", "export_eligible", "placements", "pinned_refinements",
        "pinned_decisions", "source_revision_ids", "supersedes", "derived_from_refs",
        "producer_attempt_ref", "policy_decision_ref"},
    "timeline_placement": {"placement_id", "plan_id", "plan_revision", "source_interval_ref",
        "editorial_decision_ref", "track", "order_index", "timeline_start_ticks",
        "timeline_end_ticks", "mapping_artifact_ref", "timeline_domain", "playback_speed",
        "transition", "endpoint_semantics"},
    "mapping_artifact": {"mapping_id", "artifact_type", "digest", "digest_algorithm", "parents",
        "producer_attempt_id", "retention", "availability", "hop", "method", "mapping_form",
        "params", "validated_sample", "residual", "exactness", "reconstruction",
        "parent_artifact_digest", "from_domain", "to_domain"},
    "qc_report": {"report_id", "artifact_id", "qc_scope", "edit_qc_status", "checks",
        "supporting_evidence_refs", "verifier_attestation_ref", "render_artifact_ref"},
    "verifier_attestation": {"attestation_id", "subject_assertion_refs", "verifier_entry_point_id",
        "verifier_attempt_id", "producing_entry_point_ids", "named_inputs", "named_input_digest",
        "method", "configuration_digest", "observations", "observed_result", "agreement",
        "independent_of_producer", "residual", "tool_and_runtime_identity", "expected_total_tests",
        "NOT_OBSERVED"},
    "fixture_attestation": {"fixture_id", "fixture_scope", "principal_kind", "production_eligible",
        "real_authority_eligible", "generated_from_recipe_ref", "recipe_digest", "oracle_refs",
        "NOT_OBSERVED"},
    "run_manifest": {"run_id", "attempt_id", "idempotency_key", "input_revision_refs",
        "policy_decision_refs", "profile_config_digests", "tool_runtime_observations",
        "output_artifact_digests", "failures", "resource_evidence_ref",
        "declared_determinism_scope", "NOT_OBSERVED"},
}

# Additive-optional properties a root ruling explicitly sanctioned (R-07.b / R-03.3). Anything outside
# Appendix A plus this map is an unsanctioned widening and fails the check.
#
# Gen-3 authority-protocol epoch (run-20260915-gate3-authority-protocol-v1): the OWNER-APPROVED
# implementation plan's "Schema Plan" section sanctions exactly the additive-optional properties
# below -- "Every Gate-3 schema change is additive and properties-only: `required` does not grow,
# `additionalProperties: false` is never relaxed." Authority: approved implementation plan
# `c926195b19edea00171f1824299dbb9d4cbdde02`, Schema Plan table, and approved design spec
# `b974582134f193bdd262edc4f80eadca5bf74d3e` §22. Registering a sanctioned delta does NOT widen the
# check: `extra = declared - expected - sanctioned` still fails on anything else.
SANCTIONED_ADDITIVE = {
    "refinement": {"extent_state", "last_frame_extent", "tail_measurement_ref",
                   # Gen-3: separate authority-bearing evidence identity (Spec §15).
                   "evidence_digest"},
    "verifier_attestation": {
        # Gen-3: attestation evidence identity (Spec §15) + the evidence each observation verified
        # (Spec §12.1/§13.2). `observed_evidence_ref` lives on observation ITEMS; listed here too so
        # the registry is complete and a future top-level move cannot slip through unregistered.
        "evidence_digest", "observed_evidence_ref"},
    "edit_plan_revision": {
        # Gen-3: structural-vs-authority export split (Spec §20.3) and the (refinement_id,
        # evidence_digest) authority pin (Spec §16).
        "export_plan_structurally_valid", "pinned_evidence_digests"},
}

CANONICAL_VOCABULARIES = {
    "time_domain": {"semantic_seconds", "technical_window", "matched_offset", "source_pts",
                    "source_frame", "proxy_time", "timeline_time", "rendered_output"},
    "edit_qc_status": {"DRAFT", "REFINED", "REVIEWED", "RENDERED", "PASS", "REVISE", "BLOCKED"},
    "evidence_class": {"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
                       "EDITORIAL_INFERENCE"},
    "producer_kind": {"human", "deterministic_tool", "model", "comparison_method"},
    "assertion_status": {"ACTIVE", "UNCERTAIN", "NOT_OBSERVED", "SUPERSEDED"},
    "provider_status": {"SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "ESCALATED"},
    "refinement_eligibility": {"ELIGIBLE", "NOT_ELIGIBLE", "BLOCKED"},
    "method_kind": {"deterministic", "model_scored", "human_judged"},
    "precision": {"semantic-window", "source-pts", "source-frame", "timeline-rational",
                  "rendered-output"},
    "qc_scope": {"technical", "editorial"},
}

G3_LOCAL_TOKENS = {
    "SYNTHETIC_FIXTURE", "SYNTHETIC_HUMAN", "DETERMINISTIC_TOOL", "REAL", "NONE",
    "AGREE", "DISAGREE", "FAIL", "NOT_RUN",
    "1.0", "HARD_CUT", "half_open",
    "RETENTION", "presentation",
    "mapping_artifact", "exact", "affine", "piecewise", "piecewise_segments", "frame_list",
    "quantized", "identity", "unverified",
    "source_pts_to_frame", "frame_to_proxy", "proxy_to_timeline", "timeline_to_rendered",
    "gate3.ingress_candidate", "gate3.prerevision", "gate3.refinement",
    "gate3.editorial_decision", "gate3.presentation_manifest", "gate3.edit_plan_revision",
    "gate3.timeline_placement", "gate3.mapping_artifact", "gate3.qc_report",
    "gate3.verifier_attestation", "gate3.fixture_attestation", "gate3.run_manifest",
}
CROSS_GATE_TOKENS = {"PENDING", "ACCEPT", "REJECT", "MODIFY", "ALLOW", "DENY", "EFFECTIVE",
                     "REVOKED", "EXPIRED"}


def git(repo: pathlib.Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True,
                          check=True).stdout


def committed_paths(repo: pathlib.Path, base: str) -> list[str]:
    """Paths that are part of the integrated artifact set: committed since base, or staged."""
    out = git(repo, "diff", "--name-only", f"{base}..HEAD")
    staged = git(repo, "diff", "--name-only", "--cached")
    paths = set()
    for blob in (out, staged):
        paths.update(p for p in blob.split("\n") if p.strip())
    return sorted(paths)


def untracked_paths(repo: pathlib.Path) -> list[str]:
    """Untracked, non-ignored files present in the worktree (informational, never integrated)."""
    out = git(repo, "ls-files", "--others", "--exclude-standard")
    return sorted(p for p in out.split("\n") if p.strip())


def changed_paths(repo: pathlib.Path, base: str) -> list[str]:
    """Everything that could be integrated: committed, staged, or modified."""
    paths = set(committed_paths(repo, base))
    for blob in (git(repo, "diff", "--name-only"),):
        paths.update(p for p in blob.split("\n") if p.strip())
    return sorted(paths)


def is_generated(path: str) -> bool:
    """Generated / local-only paths that are never part of the frozen artifact set.

    `docs/gate3/**` is the authoritative runner's own output directory: the root keeps it untracked
    deliberately (ledger section 5). `__pycache__` and `.pyc` are build residue.
    """
    return (path.startswith("docs/gate3/") or "/__pycache__/" in path or path.endswith(".pyc")
            or path.startswith("__pycache__/") or path.startswith(".gate3-artifacts/"))


def blob_sha1(repo: pathlib.Path, path: str) -> str | None:
    p = repo / path
    if not p.is_file():
        return None
    data = p.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_placeholders(repo: pathlib.Path, paths: list[str]) -> tuple[bool, list[str]]:
    findings = []
    for rel in paths:
        # The checker itself necessarily contains the token list; scanning it self-matches.
        if rel.startswith("docs/agent-runs/") and rel.endswith("gate3_static_checks.py"):
            continue
        p = repo / rel
        if not p.is_file() or not rel.endswith(SCANNED_SUFFIXES):
            continue
        try:
            text = p.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            hits = [t for t in PLACEHOLDER_TOKENS if t in line]
            # A line naming two or more of the tokens is a token LIST (e.g. Appendix A.13's own
            # `test_no_placeholder_text_in_any_schema` scans for ("TBD","TODO","FIXME")), not a
            # placeholder. Treating it as a finding is a self-referential false positive.
            if len(hits) >= 2:
                continue
            for token in hits:
                findings.append(f"{rel}:{lineno}: placeholder token {token!r}")
    return (not findings), findings


def check_scope(repo: pathlib.Path, paths: list[str], base: str) -> tuple[bool, list[str]]:
    findings, ok = [], True
    integrated = committed_paths(repo, base)
    for rel in integrated:
        if is_generated(rel):
            findings.append(f"skipped (generated/local-only, not integrated): {rel}")
            continue
        if any(rel.startswith(p) for p in FORBIDDEN_PREFIXES):
            findings.append(f"FORBIDDEN Candidate-B namespace path: {rel}")
            ok = False
            continue
        if rel in AUTHORIZED_EXACT or any(rel.startswith(p) for p in AUTHORIZED_PREFIXES):
            continue
        findings.append(f"OUTSIDE authorized scope: {rel}")
        ok = False
    extra = [p for p in untracked_paths(repo) if not is_generated(p)]
    if extra:
        findings.append(f"NOTE untracked non-generated files present (NOT integrated, not part of the "
                        f"frozen SHA): {extra}")
    blob = blob_sha1(repo, CANONICAL_CONTRACT_PATH)
    if blob != CANONICAL_CONTRACT_BLOB:
        findings.append(
            f"canonical shared contract changed: {CANONICAL_CONTRACT_PATH} blob {blob} "
            f"!= {CANONICAL_CONTRACT_BLOB}")
        ok = False
    findings.append(f"integrated paths checked: {len([p for p in integrated if not is_generated(p)])}")
    return ok, findings


def check_blob(repo: pathlib.Path) -> tuple[bool, list[str]]:
    blob = blob_sha1(repo, CANONICAL_CONTRACT_PATH)
    p = repo / CANONICAL_CONTRACT_PATH
    size = p.stat().st_size if p.is_file() else None
    sha256 = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    line = (f"{CANONICAL_CONTRACT_PATH}: blob={blob} size={size} sha256={sha256}")
    if blob == CANONICAL_CONTRACT_BLOB:
        return True, [f"MATCH  {line}"]
    return False, [f"MISMATCH {line} expected blob {CANONICAL_CONTRACT_BLOB}"]


def _schema_tokens(doc) -> set[str]:
    out, stack = set(), [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                out.add(node["const"])
            if isinstance(node.get("enum"), list):
                out.update(v for v in node["enum"] if isinstance(v, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


def check_schemas(repo: pathlib.Path) -> tuple[bool, list[str]]:
    findings, ok = [], True
    base = repo / "schemas" / "gate3"
    allowed = (set().union(*CANONICAL_VOCABULARIES.values()) | G3_LOCAL_TOKENS | CROSS_GATE_TOKENS)
    for name, expected in EXPECTED_REQUIRED.items():
        p = base / f"{name}.json"
        if not p.is_file():
            findings.append(f"{name}: SCHEMA FILE MISSING")
            ok = False
            continue
        doc = json.loads(p.read_text())
        req = set(doc.get("required", []))
        if req != expected:
            findings.append(f"{name}: required-key drift missing={sorted(expected - req)} "
                            f"extra={sorted(req - expected)}")
            ok = False
        if doc.get("additionalProperties") is not False:
            findings.append(f"{name}: additionalProperties must be false")
            ok = False
        if not str(doc.get("title", "")).startswith("gate3."):
            findings.append(f"{name}: title must start with 'gate3.'")
            ok = False
        for token in _schema_tokens(doc):
            if token not in allowed:
                findings.append(f"{name}: invents token {token!r}")
                ok = False
        for field, canonical in CANONICAL_VOCABULARIES.items():
            node = doc.get("properties", {}).get(field)
            if isinstance(node, dict) and "enum" in node:
                extra = set(node["enum"]) - canonical
                if extra:
                    findings.append(f"{name}.{field}: extends canonical vocabulary {sorted(extra)}")
                    ok = False
    if ok:
        findings.append(f"all {len(EXPECTED_REQUIRED)} schemas conform structurally to Appendix A")
    return ok, findings


def check_inventory(repo: pathlib.Path) -> tuple[bool, list[str]]:
    """Recursive inventory vs the runner's top-level non-recursive glob."""
    findings = []
    recursive, toplevel = set(), set()
    for d in ("src/gate3", "tests/gate3", "schemas/gate3"):
        root = repo / d
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            if p.is_file():
                rel = p.relative_to(repo).as_posix()
                if is_generated(rel):
                    continue
                recursive.add(rel)
        for p in sorted(root.glob("*")):
            if p.is_file():
                rel = p.relative_to(repo).as_posix()
                if is_generated(rel):
                    continue
                toplevel.add(rel)
    for rel in ("scripts/run-gate3-suite.sh", "scripts/make-gate3-receipt.py",
                "scripts/verify-gate3.py"):
        if (repo / rel).is_file():
            recursive.add(rel)
    omitted = sorted(recursive - toplevel)
    findings.append(f"recursive load-bearing entries: {len(recursive)}")
    findings.append(f"top-level-glob entries: {len(toplevel)}")
    findings.append(f"entries the runner's non-recursive glob OMITS: {len(omitted)}")
    for rel in omitted:
        findings.append(f"  omitted: {rel}")
    return True, findings


def check_suite(repo: pathlib.Path) -> tuple[bool, list[str]]:
    findings, ok = [], True
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
    import os
    env = {**os.environ, "PYTHONPATH": "src"}
    unit = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/gate3", "-p", "test_*.py"],
        cwd=str(repo), text=True, capture_output=True, env=env)
    findings.append(f"CORRECT unit invocation (PYTHONPATH=src) exit={unit.returncode}")
    tail = (unit.stderr or unit.stdout).strip().splitlines()[-4:]
    findings.extend(f"  unit: {ln}" for ln in tail)
    if unit.returncode != 0:
        ok = False
    runner = subprocess.run(["bash", "scripts/run-gate3-suite.sh"], cwd=str(repo), text=True,
                            capture_output=True, env=env)
    findings.append(f"authoritative runner exit={runner.returncode}")
    for ln in (runner.stdout or "").strip().splitlines()[-6:]:
        findings.append(f"  runner: {ln}")
    if runner.returncode != 0:
        ok = False
    return ok, findings


def check_verifier(repo: pathlib.Path) -> tuple[bool, list[str]]:
    """R-04.a.2 — never trust the wrapper's exit code alone.

    `scripts/verify-gate3.py` was measured (lane L12, reproduced by the root) returning exit 0 while
    2 of its 3 mandatory checks report FAIL. The authoritative observation is therefore the triple:
    process exit code, `attestation.agreement`, and every entry of `checks`. Any disagreement between
    them is itself a finding.
    """
    import os
    findings: list[str] = []
    env = {**os.environ, "PYTHONPATH": "src"}
    proc = subprocess.run([sys.executable, "scripts/verify-gate3.py"], cwd=str(repo), text=True,
                          capture_output=True, env=env)
    findings.append(f"wrapper exit code = {proc.returncode}")
    try:
        report = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001 - report the raw failure
        findings.append(f"wrapper stdout is not JSON: {type(exc).__name__}: {exc}")
        findings.append(f"stdout head: {proc.stdout[:400]!r}")
        return False, findings

    checks = report.get("checks")
    agreement = (report.get("attestation") or {}).get("agreement")
    if not isinstance(checks, list) or not checks:
        findings.append("report has no `checks` list")
        return False, findings

    failed = [c for c in checks if not isinstance(c, dict) or c.get("result") != "PASS"]
    findings.append(f"agreement = {agreement!r}")
    findings.append(f"checks: {len(checks)} total, {len(failed)} not PASS")
    for c in checks:
        if isinstance(c, dict):
            findings.append(f"  {c.get('check')}: {c.get('result')}")

    ok = True
    if failed:
        findings.append("DEFECT: at least one mandatory check is not PASS")
        ok = False
    if agreement != "AGREE":
        findings.append(f"DEFECT: agreement is {agreement!r}, not 'AGREE'")
        ok = False
    if proc.returncode != 0 and not failed and agreement == "AGREE":
        findings.append("DEFECT: exit code non-zero while all checks PASS and agreement is AGREE")
        ok = False
    if proc.returncode == 0 and (failed or agreement != "AGREE"):
        findings.append("DEFECT (false GREEN): exit code 0 while checks/agreement do not all PASS")
        ok = False
    return ok, findings


def check_properties(repo: pathlib.Path) -> tuple[bool, list[str]]:
    """Independent gate for FR-10's restoration completeness (the fine gate).

    `check_schemas` above is deliberately coarse: it verifies `required` sets, `additionalProperties`,
    titles, tokens and canonical vocabularies — and it PASSES on the un-restored base. Lane R10 measured
    25 authority-invalid payloads that the base still falsely accepts, precisely because the nested
    `properties` are missing. A coarse PASS on that state would be a misleading gate, so this check
    compares each schema's DECLARED property names against the frozen Appendix A bodies.
    """
    findings: list[str] = []
    ok = True
    base = repo / "schemas" / "gate3"
    for name, expected in EXPECTED_PROPERTIES.items():
        p = base / f"{name}.json"
        if not p.is_file():
            findings.append(f"{name}: SCHEMA FILE MISSING")
            ok = False
            continue
        declared = set(json.loads(p.read_text()).get("properties", {}))
        sanctioned = SANCTIONED_ADDITIVE.get(name, set())
        missing = expected - declared
        # An additive-optional delta is legal only where a root ruling sanctioned it (R-07.b/R-03.3).
        extra = declared - expected - sanctioned
        if missing:
            findings.append(f"{name}: MISSING {len(missing)} Appendix-A properties: {sorted(missing)}")
            ok = False
        if extra:
            findings.append(f"{name}: UNEXPECTED extra properties (no sanctioning ruling): "
                            f"{sorted(extra)}")
            ok = False
    if ok:
        findings.append(f"all {len(EXPECTED_PROPERTIES)} schemas declare exactly the Appendix-A "
                        f"property sets (plus sanctioned additive deltas)")
    else:
        findings.append("FR-10 restoration is INCOMPLETE — the coarse `schemas` check cannot see this")
    return ok, findings


CHECKS = {
    "placeholders": lambda repo, paths, base: check_placeholders(repo, paths),
    "scope": lambda repo, paths, base: check_scope(repo, paths, base),
    "blob": lambda repo, paths, base: check_blob(repo),
    "schemas": lambda repo, paths, base: check_schemas(repo),
    "properties": lambda repo, paths, base: check_properties(repo),
    "inventory": lambda repo, paths, base: check_inventory(repo),
    "suite": lambda repo, paths, base: check_suite(repo),
    "verify": lambda repo, paths, base: check_verifier(repo),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", required=True, help="selected base SHA to diff against")
    ap.add_argument("--check", default="all",
                    help="comma-separated subset of: " + ",".join(CHECKS) + " or 'all'")
    args = ap.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    paths = changed_paths(repo, args.base)
    names = list(CHECKS) if args.check == "all" else [c.strip() for c in args.check.split(",")]
    bad = [n for n in names if n not in CHECKS]
    if bad:
        print(f"unknown check(s): {bad}", file=sys.stderr)
        return 2

    print(f"gate3_static_checks  repo={repo}")
    print(f"base={args.base}  head={git(repo, 'rev-parse', 'HEAD').strip()}  "
          f"changed_paths={len(paths)}")
    overall_ok = True
    for name in names:
        ok, findings = CHECKS[name](repo, paths, args.base)
        verdict = "PASS" if ok else "FAIL"
        print(f"\n[{name}] {verdict}")
        for line in findings:
            print(f"  {line}")
        overall_ok = overall_ok and ok
    print(f"\nOVERALL: {'PASS' if overall_ok else 'FAIL'}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
