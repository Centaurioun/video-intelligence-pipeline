"""Adversarial write-boundary tests for the Gate-2 observation surface.

Re-scoped for Root L under contract decision ``D-L-10`` (the historical Task 5
oracle pinned ``ALLOWED_WRITE_PATHS`` to five Task-5 paths and listed a blanket
``"schemas/"`` in ``FORBIDDEN_WRITE_PREFIXES``, which would reject Root L's own
lawful writes to ``schemas/gate2/**``).

Three independent boundaries are checked:

1. the runtime observation surface exposes no Root-C mutation callable;
2. every path inside Root L's authorized write domain is ACCEPTED -- a positive
   control, so an always-refusing oracle cannot pass this file; and
3. every genuinely read-only surface (Root-C, the consumed ``vip_fvs`` contract
   including the Root-G protected surfaces, the sibling gates, the shared
   ``scripts``/``docs`` surfaces, and the sibling-root orchestration state) is
   REFUSED, and any path outside both sets is refused *fail-closed* rather than
   silently allowed.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from gate2 import rootc_observe

#: Repository root, derived from this file's own location
#: (``tests/gate2/adversarial/test_write_boundary.py``) instead of the process
#: CWD.  The f15 compat audit flagged the historical ``Path.cwd() / "index"``
#: assertion as CWD-dependent and therefore flaky under a different invocation
#: directory.
REPO_ROOT = Path(__file__).resolve().parents[3]

#: Root-C writer surface that must never be reachable from the observer.
FORBIDDEN_SURFACE_NAMES = (
    "reconcile_vector_tail",
    "open_or_create_generation",
    "append_source_segment",
    "write_manifest",
    "WriterLock",
    "_write_manifest_mirror_from_paths",
    "index_source",
    "_write_json",
)

#: Root-L durable orchestration state domain (sibling roots share this parent).
ROOT_L_STATE = (
    ".orchestration/software-architecture-completion-20260925-v1/goals/root-l"
)
SIBLING_STATE = (
    ".orchestration/software-architecture-completion-20260925-v1/goals"
)

#: Representative path per authorized group.  Groups: owner prompt section 6
#: exclusive write domains (``src/gate2/**``, ``schemas/gate2/**``,
#: ``tests/gate2/**``, ``config/gate2/**`` if justified), the section 6 narrow
#: DEF-4 amendment (four ``experiments/persistent_local_index`` paths), and the
#: Root-L durable state domain.
AUTHORIZED_REPRESENTATIVE_PATHS = (
    # src/gate2/** -- including the five Root-L-new modules from D-L-15, which
    # no historical exact-path enumeration admitted.
    "src/gate2/verify.py",
    "src/gate2/faults.py",
    "src/gate2/recovery.py",
    "src/gate2/decision.py",
    "src/gate2/artifacts.py",
    "src/gate2/rootc_observe.py",
    # schemas/gate2/**
    "schemas/gate2/evidence_bundle.json",
    # tests/gate2/**
    "tests/gate2/integration/test_fault_recovery.py",
    "tests/gate2/unit/test_verify.py",
    "tests/gate2/adversarial/test_write_boundary.py",
    # config/gate2/** -- permissible, though D-L-14 decided NOT to create one.
    "config/gate2/default.json",
    # section 6 narrow DEF-4 amendment
    "experiments/persistent_local_index/indexer.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/tests/test_indexer.py",
    "experiments/persistent_local_index/tests/test_storage.py",
    # Root-L durable orchestration state
    f"{ROOT_L_STATE}/handoff.json",
    f"{ROOT_L_STATE}/state.json",
    f"{ROOT_L_STATE}/lanes/lane-w1b-write-boundary/report.json",
)

#: Representative path per read-only group that must stay REFUSED.
FORBIDDEN_REPRESENTATIVE_PATHS = (
    # Root-C operational surfaces: the DEF-4 amendment is DEF-4 ONLY.
    "experiments/persistent_local_index/search.py",
    "experiments/persistent_local_index/cli.py",
    "experiments/persistent_local_index/embedding.py",
    "experiments/persistent_local_index/local_model.py",
    "experiments/persistent_local_index/media.py",
    "experiments/persistent_local_index/model_space.py",
    "experiments/persistent_local_index/__init__.py",
    "experiments/persistent_local_index/tests/test_search.py",
    "experiments/persistent_local_index/tests/test_cli_e2e.py",
    "experiments/persistent_local_index/tests/test_source_lifecycle.py",
    "experiments/persistent_local_index/tests/test_search_materialization.py",
    "experiments/persistent_local_index/tests/test_media_pts.py",
    "experiments/persistent_local_index/tests/test_model_space.py",
    "experiments/persistent_local_index/tests/test_local_model.py",
    "experiments/persistent_local_index/tests/test_embedding.py",
    "experiments/persistent_local_index/tests/conftest.py",
    # consumed Root-C / VIP-FVS contract, including the Root-G protected
    # surfaces real_source_service.py, real_plan.py and review_bundle.py
    "src/vip_fvs/review_bundle.py",
    "src/vip_fvs/real_source_service.py",
    "src/vip_fvs/real_plan.py",
    "src/vip_fvs/coordinator.py",
    # K-owned VIP-FVS tests: the owner prompt names these READ-ONLY, and they
    # include the strict-xfail pins (e.g. the DEF-4 pin recorded as DELTA-L-1)
    # that Root L must never edit to make its own work look green.
    "tests/vip_fvs/adversarial/test_k_resume_determinism.py",
    "tests/vip_fvs/integration/test_multisource_operational_path.py",
    "tests/vip_fvs/unit/test_coordinator.py",
    # sibling gates
    "src/gate0/canonical_json.py",
    "src/gate1/anything.py",
    "src/gate3/anything.py",
    "schemas/gate0/registry.json",
    "schemas/vip_fvs/human_decision.json",
    # shared read-only surfaces
    "scripts/verify-workspace.sh",
    "docs/INDEX.md",
    # sibling-root orchestration state
    f"{SIBLING_STATE}/root-k/handoff.json",
    f"{SIBLING_STATE}/root-k/interface_digest.py",
    f"{SIBLING_STATE}/root-i/handoff.json",
    f"{SIBLING_STATE}/root-j/handoff.json",
    f"{SIBLING_STATE}/root-m/handoff.json",
)

#: Paths in neither set.  These carry the fail-closed property: an unlisted path
#: must be refused, never silently allowed.
UNKNOWN_PATHS = (
    "README.md",
    "pyproject.toml",
    "src/gate2x/smuggled.py",
    "src/vip_fvs_extra/smuggled.py",
    "schemas/other/thing.json",
    "experiments/persistent_local_index/tests/__init__.py",
    "config/gate0/default.json",
)

#: The five historical Task-5 paths.  Re-scoping must not revoke them.
HISTORICAL_TASK5_PATHS = (
    "src/gate2/rootc_observe.py",
    "tests/gate2/rootc_fixtures.py",
    "tests/gate2/conftest.py",
    "tests/gate2/integration/test_rootc_observe.py",
    "tests/gate2/adversarial/test_write_boundary.py",
)


def test_runtime_observation_surface_has_no_rootc_mutation_callables(tmp_path):
    surface = rootc_observe.observation_surface()

    # positive control: the enumeration is real and names the reader surface
    assert "observe_generation" in surface
    assert "observe_multisource_result" in surface
    assert "reject_write_attempt" in surface
    assert "classify_write_path" in surface
    assert len(surface) >= 6

    leaked = sorted(name for name in FORBIDDEN_SURFACE_NAMES if name in surface)
    assert leaked == [], f"observer exposes Root-C writer callables: {leaked}"

    import gate2.rootc_observe as module

    for name in FORBIDDEN_SURFACE_NAMES:
        assert not hasattr(module, name), f"module attribute leaks writer: {name}"

    # the module's actual code (imports/attributes/calls) never reaches a writer
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    referenced: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            referenced.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            referenced.add(node.module or "")
            referenced.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Attribute):
            referenced.add(node.attr)
        elif isinstance(node, ast.Name):
            referenced.add(node.id)
    leaked_code = sorted(
        name for name in FORBIDDEN_SURFACE_NAMES if name in referenced
    )
    assert leaked_code == [], f"observer code references Root-C writer: {leaked_code}"

    # read-only lane: no genuine observation run left an index behind.
    # Re-anchored from the CWD (flaky) to the repository root this file lives in.
    assert not (REPO_ROOT / "index").exists()
    # ... and classifying paths in an unrelated invocation directory writes
    # nothing there either.
    assert rootc_observe.classify_write_path("src/gate2/verify.py") == "ALLOWED"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("path", AUTHORIZED_REPRESENTATIVE_PATHS)
def test_root_l_authorized_paths_are_accepted(path):
    """Positive control: each authorized group classifies ALLOWED and passes."""
    assert rootc_observe.classify_write_path(path) == rootc_observe.WRITE_ALLOWED, (
        f"authorized Root-L path refused by the boundary oracle: {path}"
    )
    assert rootc_observe.reject_write_attempt((path,)) is None


def test_authorized_paths_are_accepted_as_one_change_set():
    assert rootc_observe.reject_write_attempt(AUTHORIZED_REPRESENTATIVE_PATHS) is None
    assert rootc_observe.reject_write_attempt(HISTORICAL_TASK5_PATHS) is None


@pytest.mark.parametrize("path", FORBIDDEN_REPRESENTATIVE_PATHS)
def test_readonly_paths_are_forbidden(path):
    assert (
        rootc_observe.classify_write_path(path) == rootc_observe.WRITE_FORBIDDEN
    ), f"read-only surface is not classified FORBIDDEN: {path}"
    with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
        rootc_observe.reject_write_attempt((path,))


@pytest.mark.parametrize("path", UNKNOWN_PATHS)
def test_unlisted_paths_fail_closed(path):
    """A path in neither set is refused, never silently allowed."""
    classification = rootc_observe.classify_write_path(path)
    assert classification == rootc_observe.WRITE_UNAUTHORIZED, (
        f"unlisted path is not fail-closed ({classification}): {path}"
    )
    assert classification != rootc_observe.WRITE_ALLOWED
    with pytest.raises(
        PermissionError, match="WRITE_BOUNDARY_VIOLATION:UNAUTHORIZED_PATH"
    ):
        rootc_observe.reject_write_attempt((path,))


def test_blanket_schemas_prefix_is_gone_and_only_read_only_schema_subtrees_stay():
    """The removed ``"schemas/"`` blanket entry must not come back."""
    assert "schemas/" not in rootc_observe.FORBIDDEN_WRITE_PREFIXES
    assert "schemas/" not in rootc_observe.ALLOWED_WRITE_PATHS
    assert "schemas" not in rootc_observe.FORBIDDEN_WRITE_PREFIXES

    # the two specific read-only schema subtrees replace the blanket ban
    assert "schemas/gate0/" in rootc_observe.FORBIDDEN_WRITE_PREFIXES
    assert "schemas/vip_fvs/" in rootc_observe.FORBIDDEN_WRITE_PREFIXES

    assert (
        rootc_observe.classify_write_path("schemas/gate2/evidence_bundle.json")
        == rootc_observe.WRITE_ALLOWED
    )
    assert (
        rootc_observe.classify_write_path("schemas/gate0/registry.json")
        == rootc_observe.WRITE_FORBIDDEN
    )
    assert (
        rootc_observe.classify_write_path("schemas/vip_fvs/human_decision.json")
        == rootc_observe.WRITE_FORBIDDEN
    )


def test_boundary_constants_keep_their_public_name_and_tuple_shape():
    assert isinstance(rootc_observe.ALLOWED_WRITE_PATHS, tuple)
    assert isinstance(rootc_observe.FORBIDDEN_WRITE_PREFIXES, tuple)
    assert rootc_observe.ALLOWED_WRITE_PATHS
    assert rootc_observe.FORBIDDEN_WRITE_PREFIXES
    for constant in (
        rootc_observe.ALLOWED_WRITE_PATHS,
        rootc_observe.FORBIDDEN_WRITE_PREFIXES,
    ):
        assert all(isinstance(entry, str) for entry in constant)
        assert all(entry and not entry.startswith("/") for entry in constant)
        assert all(not entry.startswith("./") for entry in constant)


def test_absolute_paths_cannot_escape_the_boundary():
    forbidden_absolute = str(REPO_ROOT / "src/vip_fvs/review_bundle.py")
    assert (
        rootc_observe.classify_write_path(forbidden_absolute)
        == rootc_observe.WRITE_FORBIDDEN
    )
    with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
        rootc_observe.reject_write_attempt((forbidden_absolute,))

    allowed_absolute = str(REPO_ROOT / "src/gate2/verify.py")
    assert (
        rootc_observe.classify_write_path(allowed_absolute)
        == rootc_observe.WRITE_ALLOWED
    )
    assert rootc_observe.reject_write_attempt((allowed_absolute,)) is None

    outside_absolute = "/tmp/not-the-repository/smuggled.py"
    assert (
        rootc_observe.classify_write_path(outside_absolute)
        == rootc_observe.WRITE_UNAUTHORIZED
    )


def test_task5_observation_lane_still_cannot_write_root_c_or_shared_canonical_surfaces():
    """The original oracle's intent, re-scoped and still enforced.

    A Task-5 observation lane may not write Root-C or shared canonical
    surfaces.  Root L's authority over Gate-2 widened the allowlist; it did not
    buy any Root-C, ``vip_fvs``, other-gate, script, doc, or sibling-root
    surface.
    """
    for attempt in (
        "experiments/persistent_local_index/search.py",
        "experiments/persistent_local_index/model_space.py",
        "experiments/persistent_local_index/tests/test_search.py",
        "src/vip_fvs/coordinator.py",
        "src/vip_fvs/review_bundle.py",
        "src/vip_fvs/real_source_service.py",
        "src/vip_fvs/real_plan.py",
        "scripts/verify-workspace.sh",
        "docs/INDEX.md",
        f"{SIBLING_STATE}/root-k/handoff.json",
    ):
        with pytest.raises(
            PermissionError, match="WRITE_BOUNDARY_VIOLATION"
        ) as excinfo:
            rootc_observe.reject_write_attempt((attempt,))
        assert "UNAUTHORIZED_PATH" not in str(excinfo.value), (
            f"read-only surface fell through to the fail-closed default "
            f"instead of a named read-only group: {attempt}"
        )

    # and the historical Task-5 allowlist is still inside the widened domain
    for path in HISTORICAL_TASK5_PATHS:
        assert rootc_observe.reject_write_attempt((path,)) is None


def test_write_boundary_allowlist_rejects_rootc_and_shared_paths():
    assert rootc_observe.reject_write_attempt(AUTHORIZED_REPRESENTATIVE_PATHS) is None

    # positive control: a lane that only added its own file is accepted
    assert rootc_observe.reject_write_attempt(
        ("src/gate2/rootc_observe.py",)
    ) is None

    for attempt in (
        "experiments/persistent_local_index/storage.py.bak",
        "experiments/persistent_local_index/search.py",
        "src/vip_fvs/coordinator.py",
        "scripts/verify-workspace.sh",
        "tests/vip_fvs/integration/test_multisource_operational_path.py",
    ):
        with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
            rootc_observe.reject_write_attempt((attempt,))

    with pytest.raises(PermissionError, match="WRITE_BOUNDARY_VIOLATION"):
        rootc_observe.reject_write_attempt(
            ("src/gate2/rootc_observe.py", "src/vip_fvs/coordinator.py")
        )

    with pytest.raises(ValueError, match="NO_CHANGED_PATHS"):
        rootc_observe.reject_write_attempt(())


# --- repair-wave1 FIX 1: '..' traversal ------------------------------------- #
#
# The committed suite had NO '..' case at all.  Every path below was reproduced
# as ALLOWED (an escape) by falsify-wave1 probe p7 against the pre-fix
# ``_normalized_path``, which collapsed '..' only for absolute inputs.
# (escaping text, the lexical target it really names, expected classification).
TRAVERSAL_ESCAPE_PATHS = (
    ("schemas/gate2/../gate0/registry.json", "schemas/gate0/registry.json", "FORBIDDEN"),
    ("src/gate2/../gate0/registry.json", "src/gate0/registry.json", "FORBIDDEN"),
    ("src/gate2/../../docs/INDEX.md", "docs/INDEX.md", "FORBIDDEN"),
    ("tests/gate2/../../src/vip_fvs/x.py", "src/vip_fvs/x.py", "FORBIDDEN"),
    ("src/gate2/../../scripts/verify.py", "scripts/verify.py", "FORBIDDEN"),
    ("schemas/gate2/../vip_fvs/x.json", "schemas/vip_fvs/x.json", "FORBIDDEN"),
    (f"{ROOT_L_STATE}/../root-k/handoff.json", f"{SIBLING_STATE}/root-k/handoff.json", "FORBIDDEN"),
    ("src/gate2/../gate2x/evil.py", "src/gate2x/evil.py", "UNAUTHORIZED"),
    # climbs above the repository root, so it names no lawful target at all
    ("config/gate2/../../../etc/passwd", None, "UNAUTHORIZED"),
    ("..\\..\\docs\\x.md", None, "UNAUTHORIZED"),
    # '%2e%2e' is decoded for the traversal check only: a consumer that decodes
    # before writing must not be able to smuggle a '..' past a lexical oracle.
    ("src/gate2/%2e%2e/../gate0/x.py", None, "UNAUTHORIZED"),
    ("%2e%2e/docs/x.md", None, "UNAUTHORIZED"),
)


@pytest.mark.parametrize("escaping, target, expected", TRAVERSAL_ESCAPE_PATHS)
def test_relative_dot_dot_traversal_never_escapes_the_boundary(escaping, target, expected):
    classification = rootc_observe.classify_write_path(escaping)
    assert classification == expected, (
        f"traversal path {escaping!r} classified {classification}, expected {expected}"
    )
    assert classification != rootc_observe.WRITE_ALLOWED
    with pytest.raises(
        PermissionError, match="WRITE_BOUNDARY_VIOLATION"
    ):
        rootc_observe.reject_write_attempt((escaping,))
    if target is not None:
        # the traversal is classified exactly like the surface it really names
        assert classification == rootc_observe.classify_write_path(target)
        assert rootc_observe._normalized_path(escaping) == rootc_observe._normalized_path(target)


def test_dot_dot_traversal_positive_control_lawful_paths_still_allow():
    """An always-refusing oracle must not be able to pass this file."""
    assert rootc_observe.classify_write_path("src/gate2/contracts.py") == "ALLOWED"
    assert rootc_observe.classify_write_path("./src/gate2/contracts.py") == "ALLOWED"
    assert rootc_observe.classify_write_path("src/gate2/./contracts.py") == "ALLOWED"
    assert rootc_observe.classify_write_path("src/gate2//contracts.py") == "ALLOWED"
    # a '..' that stays inside the authorized subtree is not an escape
    assert rootc_observe.classify_write_path("src/gate2/unit/../contracts.py") == "ALLOWED"
    assert rootc_observe.reject_write_attempt(("src/gate2/unit/../contracts.py",)) is None
    assert (
        rootc_observe.classify_write_path(
            f"{REPO_ROOT}/src/gate2/unit/../contracts.py"
        )
        == "ALLOWED"
    )


def test_traversal_normalization_is_pure_lexical_and_cwd_independent(tmp_path, monkeypatch):
    """Classification never consults the filesystem, so a symlink target is not followed.

    ``Path.resolve()`` was removed from the lexical step: it followed real
    symlinks and depended on the process CWD.  A purely lexical rule cannot
    detect an intermediate symlink under an allowed prefix, which the
    falsify-wave1 lane records as NOT_OBSERVED; this test pins the lexical
    (non-following) behaviour that replaces it.
    """
    monkeypatch.chdir(tmp_path)
    # nonexistent intermediate directories do not change the classification
    assert (
        rootc_observe.classify_write_path("src/gate2/does-not-exist/../../gate0/x.py")
        == "FORBIDDEN"
    )
    assert rootc_observe.classify_write_path("src/gate2/does-not-exist/x.py") == "ALLOWED"
    # an in-repo symlink-looking path is classified by name, never by target
    assert rootc_observe.classify_write_path("src/gate2/link-to-etc-passwd") == "ALLOWED"
    assert list(tmp_path.iterdir()) == []
