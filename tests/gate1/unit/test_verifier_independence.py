"""Independence oracle for the Gate-1 verifier (owner/coordinator adjudication J-R7).

``gate1.verify`` is only meaningful if it is genuinely independent of the producer it
audits.  The historical oracle was a three-substring source scan, which a late, aliased,
or indirect import slips past.  This module replaces it with independent layers, each
proved to have teeth against inline module sources:

* a static ``ast`` oracle over ``src/gate1/verify.py`` that refuses any import statement
  able to reach ``gate1.ranking``, ``gate1.evaluation``, ``gate1.synthetic``, or
  ``gate1.control`` in any form -- absolute, relative, aliased, or nested inside a
  function, class, ``try``/``except``, or dead branch;
* a compiled-code-object oracle over the bytecode graph (``co_names``, closure names, and
  non-docstring string literals across every nested code object) that refuses the producer
  entry-point *names* even when no import statement survives static inspection;
* a fresh-interpreter oracle that proves importing ``gate1.verify`` alone pulls no
  producer module into ``sys.modules``, so a transitive dependency chain cannot hide;
* a runtime poison oracle that seals a genuine run root with the producer, replaces every
  live ``gate1`` binding of the producer entry points with a raising poison, and proves
  ``gate1.verify.verify_run`` still recomputes the identical report.

The poison layer is deliberately blind to an import-time rebinding (``from .ranking import
rank`` makes a later ``setattr(gate1.ranking, "rank", ...)`` invisible), so it also poisons
every already-imported module that rebound the same function object.  That is exactly why
the structural layers are kept alongside it: neither layer alone is sufficient.
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

import gate1.control
import gate1.evaluation
import gate1.ranking
import gate1.synthetic
import gate1.verify

REPO_ROOT = Path(__file__).resolve().parents[3]
VERIFY_SOURCE_PATH = Path(gate1.verify.__file__)

# The producer surface the verifier must never depend on.
PRODUCER_MODULES = ("gate1.ranking", "gate1.evaluation", "gate1.synthetic", "gate1.control")
PRODUCER_ENTRY_POINTS = (
    ("gate1.ranking", "rank"),
    ("gate1.evaluation", "evaluate"),
    ("gate1.synthetic", "produce_synthetic_arms"),
    ("gate1.control", "run_synthetic"),
)
PRODUCER_MODULE_BASENAMES = frozenset(name.rpartition(".")[2] for name in PRODUCER_MODULES)
PRODUCER_FUNCTION_NAMES = frozenset(attribute for _, attribute in PRODUCER_ENTRY_POINTS)
FORBIDDEN_CODE_NAMES = PRODUCER_MODULE_BASENAMES | PRODUCER_FUNCTION_NAMES

# The verifier's own dependency surface, read off the current relative imports.  A new
# dependency outside this set must be an explicit adjudication, not a silent drift.
VERIFIER_DEPENDENCY_ALLOWLIST = frozenset({
    "accounting", "artifacts", "canonical", "comparison", "descriptors",
    "errors", "schema_validator", "splits", "types",
})

GATE1_PACKAGE = "gate1"
POISON_MESSAGE = "must not be called during verification"


# --------------------------------------------------------------------------------------
# Detector: static import oracle (ast)
# --------------------------------------------------------------------------------------

def _is_producer_module(dotted: str) -> bool:
    """True when a dotted module path is a producer module or one of its submodules."""
    return any(dotted == module or dotted.startswith(module + ".") for module in PRODUCER_MODULES)


def _resolve_relative(module: str | None, level: int, package: str = GATE1_PACKAGE) -> str:
    """Resolve a relative import to an absolute dotted path inside ``package``.

    ``verify.py`` lives in ``gate1``, so level 1 is the ``gate1`` package itself and every
    extra level walks one package parent out.
    """
    if level == 0:
        return module or ""
    parts = package.split(".")
    keep = len(parts) - (level - 1)
    base = parts[:keep] if keep > 0 else []
    if module:
        base = base + module.split(".")
    return ".".join(base)


def _statement_text(node: ast.Import | ast.ImportFrom) -> str:
    if isinstance(node, ast.Import):
        names = ", ".join(alias.name + (f" as {alias.asname}" if alias.asname else "")
                          for alias in node.names)
        return f"import {names}"
    dotted = "." * node.level + (node.module or "")
    names = ", ".join(alias.name + (f" as {alias.asname}" if alias.asname else "")
                      for alias in node.names)
    return f"from {dotted} import {names}"


def _statement_producer_candidates(node: ast.Import | ast.ImportFrom) -> set[str]:
    """Every module path this statement can bind, restricted to producer paths."""
    if isinstance(node, ast.Import):
        candidates: set[str] = set()
        for alias in node.names:
            candidates.add(alias.name)
            # Inside the gate1 package a bare ``import ranking`` (or ``import ranking.sub``)
            # is ambiguous with the producer submodule, so refuse it conservatively.
            if alias.name.split(".")[0] in PRODUCER_MODULE_BASENAMES:
                candidates.add(f"{GATE1_PACKAGE}.{alias.name}")
        return {candidate for candidate in candidates if _is_producer_module(candidate)}

    base = _resolve_relative(node.module, node.level)
    candidates = {base} if base else set()
    if node.level == 0 and base and base.split(".")[0] in PRODUCER_MODULE_BASENAMES:
        candidates.add(f"{GATE1_PACKAGE}.{base}")
    for alias in node.names:
        # ``from . import ranking`` resolves to ``gate1.ranking`` here, and
        # ``from gate1 import ranking`` to the same path, so the joined candidate covers
        # both the submodule and the entry-point forms.  No bare alias is ever refused,
        # because ``from .evaluation_helpers import evaluate`` is verifier-owned code.
        candidates.add(f"{base}.{alias.name}" if base else alias.name)
    return {candidate for candidate in candidates if _is_producer_module(candidate)}


def producer_import_statements(source: str) -> list[str]:
    """Static AST oracle: every import statement that can reach a producer module."""
    findings = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        matched = sorted(_statement_producer_candidates(node))
        if matched:
            findings.append(f"line {node.lineno}: {_statement_text(node)} -> {matched}")
    return sorted(findings)


def relative_import_targets(source: str, package: str = GATE1_PACKAGE) -> frozenset[str]:
    """The ``package`` submodules a module reaches through relative imports.

    ``from .accounting import account_units`` reaches the ``accounting`` submodule;
    ``from . import schema_validator`` reaches ``schema_validator`` directly.
    """
    targets = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.ImportFrom) or not node.level:
            continue
        base = _resolve_relative(node.module, node.level, package)
        if node.module is None:
            for alias in node.names:
                dotted = f"{base}.{alias.name}" if base else alias.name
                if dotted.startswith(package + "."):
                    targets.add(dotted[len(package) + 1:])
        elif base.startswith(package + "."):
            targets.add(base[len(package) + 1:])
    return frozenset(target for target in targets if target)


def docstring_values(source: str) -> frozenset[str]:
    """Every docstring literal in a module, so the bytecode oracle can ignore prose.

    A real module docstring legitimately *names* the producer surface it refuses; only the
    docstring position is exempt, and it is identified from the syntax tree rather than
    guessed from constant ordering.
    """
    values = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        body = node.body
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            values.add(body[0].value.value)
    return frozenset(values)


# --------------------------------------------------------------------------------------
# Detector: compiled code-object oracle
# --------------------------------------------------------------------------------------

def _code_objects(code: types.CodeType):
    stack = [code]
    while stack:
        current = stack.pop()
        yield current
        for const in current.co_consts:
            if isinstance(const, types.CodeType):
                stack.append(const)


def _code_label(code: types.CodeType) -> str:
    return getattr(code, "co_qualname", code.co_name)


def module_code_object(module: types.ModuleType) -> types.CodeType:
    """The *loaded* bytecode of a module, falling back to compiling its source."""
    loader = getattr(module, "__loader__", None)
    get_code = getattr(loader, "get_code", None)
    if get_code is not None:
        try:
            code = get_code(module.__name__)
        except (ImportError, OSError):
            code = None
        if isinstance(code, types.CodeType):
            return code
    source = Path(module.__file__).read_text(encoding="utf-8")
    return compile(source, str(module.__file__), "exec")


def producer_references_in_code_graph(code: types.CodeType, *, docstrings: frozenset[str] = frozenset()) -> list[str]:
    """Runtime-structural oracle over a compiled bytecode object graph.

    Names are matched exactly, so verifier-owned vocabulary such as ``_recompute_ranking``,
    ``synthetic_v1_registry``, or the literal ``evaluation_envelope.json`` is not a finding.
    Module/function/class docstrings (supplied by ``docstring_values``) are exempt because
    prose legitimately *names* the producer surface; every other string literal that
    resolves to a producer module is a finding, so an
    ``importlib.import_module("gate1.ranking")`` cannot hide.
    """
    findings: set[str] = set()
    for current in _code_objects(code):
        label = _code_label(current)
        for name in current.co_names:
            if name in FORBIDDEN_CODE_NAMES:
                findings.add(f"{label}: code name {name!r}")
        for name in set(current.co_freevars) | set(current.co_cellvars):
            if name in FORBIDDEN_CODE_NAMES:
                findings.add(f"{label}: closure name {name!r}")
        for const in current.co_consts:
            if isinstance(const, str) and const not in docstrings and _is_producer_module(const):
                findings.add(f"{label}: literal {const!r}")
    return sorted(findings)


def producer_references_in_module(module: types.ModuleType) -> list[str]:
    """Apply the bytecode oracle to a loaded module, scoping out its docstring prose."""
    source = Path(module.__file__).read_text(encoding="utf-8")
    return producer_references_in_code_graph(
        module_code_object(module), docstrings=docstring_values(source))


# --------------------------------------------------------------------------------------
# Detector: runtime producer poison
# --------------------------------------------------------------------------------------

def _gate1_modules() -> list[types.ModuleType]:
    return [module for name, module in sorted(sys.modules.items())
            if module is not None and (name == GATE1_PACKAGE or name.startswith(GATE1_PACKAGE + "."))]


def _poison(attribute: str):
    def _poisoned(*args, **kwargs):
        raise AssertionError(f"producer entry point {attribute} {POISON_MESSAGE}")

    _poisoned.__name__ = f"poisoned_{attribute}"
    return _poisoned


@contextlib.contextmanager
def producer_entry_points_poisoned():
    """Replace *every* live gate1 binding of a producer entry point with a raising poison.

    Patching only ``gate1.ranking.rank`` would miss ``gate1.control.rank``, which the
    producer entry point bound at import time via ``from .ranking import rank``.  Scanning
    the loaded gate1 modules by object identity closes that evasion.  Originals are
    restored in ``finally`` even if the body raises.
    """
    saved: list[tuple[types.ModuleType, str, object]] = []
    try:
        for module_name, attribute in PRODUCER_ENTRY_POINTS:
            defining = importlib.import_module(module_name)
            original = getattr(defining, attribute)
            poison = _poison(attribute)
            for candidate in _gate1_modules():
                if getattr(candidate, attribute, None) is original:
                    saved.append((candidate, attribute, original))
                    setattr(candidate, attribute, poison)
        yield
    finally:
        for module, attribute, original in reversed(saved):
            setattr(module, attribute, original)


# --------------------------------------------------------------------------------------
# Run-root fixture: a genuine sealed run built by the producer
# --------------------------------------------------------------------------------------

def spec(**overrides):
    """The accepted synthetic request; mirrors the round-trip integration fixture."""
    values = {
        "mode": "SYNTHETIC",
        "comparison_id": "cmp-1",
        "protocol_id": "proto-1",
        "arm_ids": ["arm-a", "arm-b"],
        "query_ids": ["q1", "q2"],
        "candidate_ids": ["c1", "c2", "c3"],
        "scores": {
            "arm-a": {"q1": {"c1": 0.5, "c2": 0.9, "c3": 0.1}, "q2": {"c1": 0.2, "c2": 0.2, "c3": 0.7}},
            "arm-b": {"q1": {"c1": 0.9, "c2": 0.1, "c3": 0.4}, "q2": {"c1": 0.3, "c2": 0.8, "c3": 0.3}},
        },
        "labels": {"u1": 0.9, "u2": 0.9},
        "label_version": "labels-v1",
        "metric_name": "mean_label",
        "threshold": 0.5,
        "comparison": ">=",
        "execution_status": "SUCCEEDED",
    }
    values.update(overrides)
    return values


def sealed_run_root(tmp_path, name="sealed"):
    """Build a real sealed run root with the producer and return (root, verified)."""
    root = tmp_path / name
    verified = gate1.control.run_synthetic(spec(), root)
    assert verified.report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}
    return root, verified


# ======================================================================================
# (a) STRUCTURAL: the loaded verifier depends on no producer module
# ======================================================================================

def test_verify_source_declares_no_producer_import_statement():
    """Principal static oracle: no import form in verify.py can reach a producer module."""
    findings = producer_import_statements(VERIFY_SOURCE_PATH.read_text(encoding="utf-8"))
    assert findings == []


def test_verify_code_object_graph_references_no_producer_entry_point():
    """Principal bytecode oracle: the *loaded* verifier bytecode names no producer entry point."""
    code = module_code_object(gate1.verify)
    assert code.co_filename == gate1.verify.__file__, (code.co_filename, gate1.verify.__file__)
    findings = producer_references_in_module(gate1.verify)
    assert findings == []


def test_importing_the_verifier_alone_pulls_no_producer_module(tmp_path):
    """A transitive dependency chain through the verifier's own imports cannot hide.

    The in-process oracles read ``gate1.verify`` itself; this one imports it in a fresh
    interpreter and refuses any producer module that arrives in ``sys.modules`` alongside it.
    """
    script = tmp_path / "fresh_import_probe.py"
    script.write_text(
        "import json, sys\n"
        "import gate1.verify\n"
        f"producers = {list(PRODUCER_MODULES)!r}\n"
        "print(json.dumps(sorted(name for name in sys.modules if name in producers)))\n",
        encoding="utf-8",
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [entry for entry in sys.path if entry] + [str(REPO_ROOT / "src")]
    )
    completed = subprocess.run(
        [sys.executable, str(script)], env=env, capture_output=True, text=True,
        timeout=120, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout.strip()) == []


def test_verify_relative_imports_stay_within_the_verifier_dependency_allowlist():
    """The verifier's own dependency surface is frozen, so a new import is a review event."""
    source = VERIFY_SOURCE_PATH.read_text(encoding="utf-8")
    assert relative_import_targets(source) == VERIFIER_DEPENDENCY_ALLOWLIST


def test_verifier_module_binds_no_producer_object():
    """The loaded module namespace holds neither a producer module nor a producer function."""
    producers = {}
    for module_name in PRODUCER_MODULES:
        module = importlib.import_module(module_name)
        producers[id(module)] = module_name
    for module_name, attribute in PRODUCER_ENTRY_POINTS:
        producers[id(getattr(importlib.import_module(module_name), attribute))] = (
            f"{module_name}.{attribute}")
    for name, value in vars(gate1.verify).items():
        assert id(value) not in producers, (name, producers[id(value)])


# ======================================================================================
# Detector self-tests: the static oracle demonstrably fires on producer imports
# ======================================================================================

@pytest.mark.parametrize("source,expected", [
    ("import gate1.ranking\n", "gate1.ranking"),
    ("import gate1.ranking as producer_ranking\n", "gate1.ranking"),
    ("import gate1.evaluation as producer_evaluation\n", "gate1.evaluation"),
    ("import gate1.synthetic\n", "gate1.synthetic"),
    ("import gate1.control\n", "gate1.control"),
    ("import ranking\n", "gate1.ranking"),
    ("import ranking.sub\n", "gate1.ranking.sub"),
    ("import control\n", "gate1.control"),
    ("from ranking import rank\n", "gate1.ranking"),
    ("from synthetic.helpers import build\n", "gate1.synthetic"),
    ("import os, gate1.ranking\n", "gate1.ranking"),
    ("from gate1.ranking import rank\n", "gate1.ranking"),
    ("from gate1.ranking import rank as producer_rank\n", "gate1.ranking.rank"),
    ("from gate1.evaluation import evaluate\n", "gate1.evaluation"),
    ("from gate1.synthetic import produce_synthetic_arms\n", "gate1.synthetic"),
    ("from gate1.control import run_synthetic\n", "gate1.control"),
    ("from gate1 import ranking\n", "gate1.ranking"),
    ("from gate1 import control as producer_control\n", "gate1.control"),
    ("from . import ranking\n", "gate1.ranking"),
    ("from . import evaluation\n", "gate1.evaluation"),
    ("from . import synthetic\n", "gate1.synthetic"),
    ("from . import control\n", "gate1.control"),
    ("from .ranking import rank\n", "gate1.ranking"),
    ("from .ranking import rank as r\n", "gate1.ranking.rank"),
    ("from .evaluation import evaluate\n", "gate1.evaluation"),
    ("from .synthetic import produce_synthetic_arms\n", "gate1.synthetic"),
    ("from .control import run_synthetic\n", "gate1.control"),
    ("def _late():\n    from .ranking import rank\n    return rank\n", "gate1.ranking"),
    ("class _Late:\n    from .evaluation import evaluate\n", "gate1.evaluation"),
    ("try:\n    from . import synthetic\nexcept ImportError:\n    synthetic = None\n", "gate1.synthetic"),
    ("if False:\n    from .control import run_synthetic\n", "gate1.control"),
    ("def _outer():\n    def _inner():\n        from .control import run_synthetic\n        return run_synthetic\n    return _inner\n", "gate1.control"),
    ("from ..gate1 import ranking\n", "gate1.ranking"),
    ("from ..gate1.control import run_synthetic\n", "gate1.control"),
])
def test_producer_import_detector_fires_on_every_producer_import_form(source, expected):
    """Prove the static oracle has teeth: each import form is detected by construction."""
    findings = producer_import_statements(source)
    assert findings, source
    assert any(expected in finding for finding in findings), (source, findings)


_VERIFIER_OWNED_SOURCE = '''
"""A verifier-owned module that legitimately recomputes Gate-1 semantics."""
from .canonical import sha256_hex
from .artifacts import synthetic_v1_registry
from .evaluation_helpers import evaluate

def _recompute_ranking(rows, scores):
    return sorted(scores, key=lambda candidate: (-float(scores[candidate]), candidate))

def _recompute_metric(labels):
    return sum(labels.values()) / len(labels)

def verify_run(root):
    return {"evaluation_report": "evaluation_envelope.json", "registry": synthetic_v1_registry}

def _recompute_outcome(execution_status, validity, inputs, metric):
    return evaluate(metric, inputs, validity, execution_status)
'''

# The bytecode oracle matches producer *function* names exactly, so it is deliberately
# stricter than the AST oracle: a verifier-owned function literally named ``evaluate`` is a
# finding.  This sample therefore avoids that name while keeping the module-name near misses.
_VERIFIER_VOCABULARY_SOURCE = '''
"""A verifier-owned module that legitimately recomputes Gate-1 semantics."""
from .canonical import sha256_hex
from .artifacts import synthetic_v1_registry

def _recompute_ranking(rows, scores):
    return sorted(scores, key=lambda candidate: (-float(scores[candidate]), candidate))

def _recompute_metric(labels):
    return sum(labels.values()) / len(labels)

def verify_run(root):
    return {"evaluation_report": "evaluation_envelope.json", "registry": synthetic_v1_registry}
'''


@pytest.mark.parametrize("source", [
    VERIFY_SOURCE_PATH.read_text(encoding="utf-8"),
    _VERIFIER_OWNED_SOURCE,
    "import os\nimport sys\nfrom pathlib import Path\n",
    "from .accounting import account_units\nfrom .artifacts import load_closed_run\n",
    "from .types import UnitId, ExecutionStatus\n",
    "from .schema_validator import validate_document\n",
    "from .comparison import ComparisonSpec\n",
    "import os.path\n",
    "from evaluation_helpers import evaluate\n",
    "from synthetic_helpers import build\n",
])
def test_producer_import_detector_ignores_verifier_owned_and_innocuous_imports(source):
    """The static oracle must not fire on the verifier's own dependency surface."""
    assert producer_import_statements(source) == []


# ======================================================================================
# Detector self-tests: the bytecode oracle demonstrably fires on producer references
# ======================================================================================

def graph_findings(source: str) -> list[str]:
    """Compile a probe module and run the bytecode oracle over its whole object graph."""
    return producer_references_in_code_graph(
        compile(source, "<probe>", "exec"), docstrings=docstring_values(source))


@pytest.mark.parametrize("source,expected", [
    ("def f():\n    import gate1\n    return gate1.ranking.rank(None)\n", "code name 'rank'"),
    ("def f():\n    import gate1\n    return gate1.ranking\n", "code name 'ranking'"),
    ("def f():\n    from .evaluation import evaluate\n    return evaluate\n", "code name 'evaluate'"),
    ("def f():\n    import importlib\n    return importlib.import_module('gate1.synthetic')\n",
     "literal 'gate1.synthetic'"),
    ("def f():\n    import gate1\n    return gate1.control.run_synthetic\n", "code name 'run_synthetic'"),
    ("def f():\n    import gate1\n    return gate1.control\n", "code name 'control'"),
    ("def _outer():\n    def _inner():\n        return produce_synthetic_arms\n    return _inner\n",
     "code name 'produce_synthetic_arms'"),
])
def test_code_object_detector_fires_on_indirect_producer_references(source, expected):
    """A late or indirect producer reference leaves a discoverable trace in the bytecode."""
    findings = graph_findings(source)
    assert findings, source
    assert any(expected in finding for finding in findings), (source, findings)


@pytest.mark.parametrize("source,expected_finding", [
    ("VALUE = 'gate1.ranking'\n", "literal"),
    ("VALUE = 'gate1.control.run_synthetic'\n", "literal"),
])
def test_code_object_detector_fires_on_producer_module_literals(source, expected_finding):
    """An ``importlib``-based late import leaves no import statement; its literal is caught."""
    findings = graph_findings(source)
    assert findings, source
    assert any(expected_finding in finding for finding in findings), findings


@pytest.mark.parametrize("source", [
    '"""gate1.ranking.rank must never be called here."""\n\nVALUE = 1\n',
    _VERIFIER_VOCABULARY_SOURCE,
    "def _recompute_ranking(rows, scores):\n    return sorted(scores, key=scores.get)\n",
    "def verify_run(root):\n    return 'evaluation_envelope.json'\n",
])
def test_code_object_detector_ignores_verifier_owned_vocabulary_and_docstrings(source):
    """Exact-name matching and docstring scoping keep the bytecode oracle free of false alarms."""
    assert graph_findings(source) == []


def test_code_object_detector_is_conservative_about_producer_function_names():
    """The bytecode layer over-approximates on producer *function* names, deliberately.

    ``FORBIDDEN_CODE_NAMES`` matches ``rank``/``evaluate``/``produce_synthetic_arms``/
    ``run_synthetic`` exactly, so a verifier-owned function that happens to carry one of
    those names is refused even though it is not a producer dependency.  The cost is a
    review event; the alternative -- tolerating the name -- is the hole this oracle exists
    to close.  This test pins that asymmetry so it cannot be silently relaxed.
    """
    findings = graph_findings(_VERIFIER_OWNED_SOURCE)
    assert any("code name 'evaluate'" in finding for finding in findings), findings
    # The precise AST oracle is not fooled by the same module.
    assert producer_import_statements(_VERIFIER_OWNED_SOURCE) == []


def test_function_docstring_naming_the_producer_is_not_a_finding_but_a_body_literal_is():
    docstring = 'def helper():\n    """gate1.synthetic.produce_synthetic_arms is forbidden here."""\n    return 1\n'
    body = 'def helper():\n    """Innocent docs."""\n    return "gate1.synthetic.produce_synthetic_arms"\n'
    assert graph_findings(docstring) == []
    assert graph_findings(body) != []


# ======================================================================================
# (b) RUNTIME POISON over an already-built sealed run root
# ======================================================================================

def test_verification_succeeds_and_recomputes_identically_with_producers_poisoned(tmp_path):
    """Principal runtime oracle: a poisoned producer cannot change a verified recomputation."""
    root, original = sealed_run_root(tmp_path)
    with producer_entry_points_poisoned():
        # The poison is live, not silently ineffective: the producer path now raises.
        with pytest.raises(AssertionError, match=POISON_MESSAGE):
            gate1.ranking.rank(None)
        with pytest.raises(AssertionError, match=POISON_MESSAGE):
            gate1.control.run_synthetic(spec(), tmp_path / "must-not-be-built")
        assert not (tmp_path / "must-not-be-built").exists()
        # ... yet independent verification of the sealed root still succeeds.
        replayed = gate1.verify.verify_run(root)
    assert replayed.report == original.report
    assert dict(replayed.artifact_bytes) == dict(original.artifact_bytes)
    assert replayed.manifest == original.manifest
    assert replayed.report["outcome"] == original.report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}
    assert replayed.report["metric_value"] == original.report["metric_value"]


def test_runtime_poison_intercepts_producer_bindings_imported_elsewhere(tmp_path):
    """The poison reaches ``gate1.control.produce_synthetic_arms``, not just its defining module.

    ``gate1.control`` bound the producer with ``from .synthetic import produce_synthetic_arms``,
    so patching only ``gate1.synthetic`` would leave the producer path unpoisoned and the
    runtime oracle would pass vacuously.  The identity scan closes that hole; this test proves
    it, and proves the originals come back.
    """
    original = gate1.control.produce_synthetic_arms
    with producer_entry_points_poisoned():
        assert gate1.control.produce_synthetic_arms is not original
        with pytest.raises(AssertionError, match=POISON_MESSAGE):
            gate1.control.run_synthetic(spec(), tmp_path / "teeth")
        assert not (tmp_path / "teeth").exists()
    assert gate1.control.produce_synthetic_arms is original
    assert gate1.ranking.rank.__name__ == "rank"
    assert gate1.evaluation.evaluate.__name__ == "evaluate"
    assert gate1.synthetic.produce_synthetic_arms is original
    assert gate1.control.run_synthetic.__name__ == "run_synthetic"


def test_producer_poison_is_restored_even_when_the_body_raises(tmp_path):
    """A raising body must not leave the process with poisoned producer entry points."""
    original_rank = gate1.ranking.rank
    with pytest.raises(RuntimeError, match="body failed"):
        with producer_entry_points_poisoned():
            assert gate1.ranking.rank is not original_rank
            raise RuntimeError("body failed")
    assert gate1.ranking.rank is original_rank
    # The producer still works after the poison is lifted.
    root, verified = sealed_run_root(tmp_path, name="after-restore")
    assert root.is_dir() and verified.report["outcome"] in {"PASS", "FAIL", "NO_CONCLUSION"}


# ======================================================================================
# Supplementary (weaker) historical oracle, kept so the narrow check never regresses
# ======================================================================================

def test_verifier_source_lacks_the_historical_runner_producer_substrings():
    """The old three-substring scan, kept as a weaker supplementary check."""
    source = VERIFY_SOURCE_PATH.read_text(encoding="utf-8")
    for forbidden in ("from .ranking import rank", "from .evaluation import", "from .synthetic import"):
        assert forbidden not in source
