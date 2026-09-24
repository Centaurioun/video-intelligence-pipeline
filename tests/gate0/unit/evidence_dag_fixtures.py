"""Task 1-only fixtures derived from the approved V7 plan contract."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PLAN_PATH = Path("docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md")

from gate0.feasibility.macos_stage_b_evidence_constants import TestContractError

HELPER_OWNER_MANIFEST = (
    {"owner":"tests/gate0/unit/evidence_dag_fixtures.py","name":"evidence_dag_authority","signature":"evidence_dag_authority() -> AuthorityTuple"},
    {"owner":"tests/gate0/unit/evidence_dag_fixtures.py","name":"mutate_lower_hex","signature":"mutate_lower_hex(value: str) -> str"},
)


def _constants():
    from gate0.feasibility import macos_stage_b_evidence_constants as c
    return c


def evidence_dag_authority():
    c = _constants()
    return c.AuthorityTuple("1"*40, "2"*40, "3"*40, "4"*40, 1)


def mutate_lower_hex(value: str) -> str:
    if not value or any(ch not in "0123456789abcdef" for ch in value):
        raise TestContractError("expected lowercase hexadecimal")
    return ("1" if value[0] != "1" else "0") + value[1:]


@dataclass(frozen=True)
class PlanContractFixture:
    path: Path
    parser: object

    def enum_values(self, name): return self.parser.enum_values(name)
    def protocol(self, name): return self.parser.protocol(name)
    def expand_expected_new_test_node_ids(self): return self.parser.expand_expected_new_test_node_ids()
    def unbound_fixture_references(self): return self.parser.unbound_fixture_references()
    def effect_policy_mapping(self): return self.parser.effect_policy_mapping()
    def effect_policy(self): return self.parser.effect_policy()
    def allowed_commands(self): return self.parser.allowed_commands()
    def allowed_command(self, task_step_id): return self.parser.allowed_command(task_step_id)
    def stdin_block_bytes(self, block_id): return self.parser.stdin_block_bytes(block_id)
    def effect_scanner_source_contract_bytes(self): return self.parser.effect_scanner_source_contract_bytes()


import pytest

@pytest.fixture
def evidence_dag_plan_contract():
    c = _constants()
    path = PLAN_PATH
    return PlanContractFixture(path, c.load_plan_contract(path))


def load_plan_contract(path):
    c = _constants()
    return c.load_plan_contract(path)


def exact_ledger_pair_for(allowed, control_inputs=None):
    c = _constants()
    return c.exact_ledger_pair_for(allowed, control_inputs)


def exact_controlled_run_ledger_for(contract, phase, base_sha, plan_blob):
    c = _constants()
    return c.exact_controlled_run_ledger_for(contract.parser, phase, base_sha, plan_blob)


def scan_synthetic_effect_source(source):
    c = _constants()
    return c.scan_synthetic_effect_source(source)


def verify_effect_scanner_source_contract(plan_path, scanner_path):
    c = _constants()
    return c.verify_effect_scanner_source_contract(plan_path, scanner_path)


def verify_approved_plan_identity(repository_root, plan_path, expected_blob):
    c = _constants()
    return c.verify_approved_plan_identity(repository_root, plan_path, expected_blob)


def write_effect_policy_variant(tmp_path, contract, mode, field):
    c = _constants()
    return c.write_effect_policy_variant(tmp_path, contract.parser, mode, field)


def write_scanner_contract_fixture(tmp_path, source):
    c = _constants()
    return c.write_scanner_contract_fixture(tmp_path, source)

from gate0.feasibility.macos_stage_b_evidence_constants import EffectPolicy, EffectKind, EffectScanFinding, EffectScanResult, scan_production_effects

# BEGIN G0_REV18_V7_EFFECT_SCANNER_SOURCE_CONTRACT_V1
def scan_production_effects(policy: EffectPolicy) -> EffectScanResult:
    import ast
    from pathlib import Path

    def rule_matches(rule: str, symbol: str) -> bool:
        if rule.endswith("*"):
            return symbol.startswith(rule[:-1])
        return symbol == rule

    def canonical_module_name(path_text: str) -> str:
        return Path(path_text).stem

    local_roots = {
        canonical_module_name(path_text)
        for path_text in policy.production_roots
    }
    local_import_aliases: dict[str, str] = {}
    for path_text in policy.production_roots:
        canonical = canonical_module_name(path_text)
        local_import_aliases[canonical] = canonical
        if path_text.startswith("src/") and path_text.endswith(".py"):
            dotted_name = path_text[len("src/"):-len(".py")].replace("/", ".")
            local_import_aliases[dotted_name] = canonical

    def canonical_local_module(name: str) -> str | None:
        return local_import_aliases.get(name)

    def namespace_root(rule: str) -> str:
        return rule.rstrip("*").split(".", 1)[0]

    recognized_effect_roots = {
        *[namespace_root(rule) for rule in policy.process_effect_rules],
        *[namespace_root(rule) for rule in policy.traversal_effect_rules],
    }

    def is_safe_import(name: str) -> bool:
        root = name.split(".", 1)[0]
        return (
            canonical_local_module(name) is not None
            or root in recognized_effect_roots
            or any(
                name == prefix
                or name.startswith(prefix + ".")
                or (prefix.endswith("_") and name.startswith(prefix))
                for prefix in policy.safe_import_prefixes
            )
        )

    def classify(symbol: str, *, shell_true: bool) -> EffectKind | None:
        if shell_true and symbol.startswith("subprocess."):
            return EffectKind.EFFECT_UNKNOWN
        if any(
            symbol == prefix or symbol.startswith(prefix + ".")
            for prefix in policy.forbidden_network_prefixes
        ):
            return EffectKind.NETWORK
        if symbol.startswith("subprocess."):
            return EffectKind.PROCESS
        if any(rule_matches(rule, symbol) for rule in policy.process_effect_rules):
            return EffectKind.PROCESS
        if symbol == "multiprocessing" or symbol.startswith("multiprocessing."):
            return EffectKind.EFFECT_UNKNOWN
        if any(rule_matches(rule, symbol) for rule in policy.traversal_effect_rules):
            return EffectKind.TRAVERSAL
        if symbol.startswith("os."):
            if symbol in policy.os_harmless_call_allowlist:
                return None
            return EffectKind.EFFECT_UNKNOWN
        if symbol.startswith("asyncio."):
            if symbol in policy.asyncio_harmless_call_allowlist:
                return None
            return EffectKind.EFFECT_UNKNOWN
        if symbol.startswith("Path."):
            if symbol in policy.path_harmless_call_allowlist:
                return None
            return EffectKind.EFFECT_UNKNOWN
        root = symbol.split(".", 1)[0]
        if root not in local_roots and not is_safe_import(symbol):
            return EffectKind.EFFECT_UNKNOWN
        return None

    parsed: dict[str, tuple[str, ast.Module]] = {}
    module_aliases: dict[str, dict[str, str]] = {}
    import_findings: list[EffectScanFinding] = []

    for path_text in policy.production_roots:
        module_name = canonical_module_name(path_text)
        source = Path(path_text).read_text(encoding="utf-8")
        tree = ast.parse(source, filename=path_text)
        parsed[module_name] = (path_text, tree)
        aliases: dict[str, str] = {}

        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported = alias.name
                    aliases[alias.asname or imported.split(".", 1)[0]] = (
                        canonical_local_module(imported) or imported
                    )
                    if any(
                        imported == prefix or imported.startswith(prefix + ".")
                        for prefix in policy.forbidden_network_prefixes
                    ):
                        import_findings.append(
                            EffectScanFinding(
                                kind=EffectKind.NETWORK,
                                module=module_name,
                                function="<module>",
                                symbol=imported,
                                line=node.lineno,
                            )
                        )
                    elif imported == "multiprocessing" or imported.startswith("multiprocessing."):
                        import_findings.append(
                            EffectScanFinding(
                                kind=EffectKind.EFFECT_UNKNOWN,
                                module=module_name,
                                function="<module>",
                                symbol=imported,
                                line=node.lineno,
                            )
                        )
                    elif not is_safe_import(imported):
                        import_findings.append(
                            EffectScanFinding(
                                kind=EffectKind.EFFECT_UNKNOWN,
                                module=module_name,
                                function="<module>",
                                symbol=imported,
                                line=node.lineno,
                            )
                        )
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_module = node.module
                for alias in node.names:
                    imported = f"{imported_module}.{alias.name}"
                    imported_module_target = canonical_local_module(imported)
                    imported_parent = canonical_local_module(imported_module)
                    if imported_module_target is not None:
                        aliases[alias.asname or alias.name] = imported_module_target
                    elif imported_parent is not None:
                        aliases[alias.asname or alias.name] = f"{imported_parent}.{alias.name}"
                    else:
                        aliases[alias.asname or alias.name] = imported
                if any(
                    imported_module == prefix or imported_module.startswith(prefix + ".")
                    for prefix in policy.forbidden_network_prefixes
                ):
                    import_findings.append(
                        EffectScanFinding(
                            kind=EffectKind.NETWORK,
                            module=module_name,
                            function="<module>",
                            symbol=imported_module,
                            line=node.lineno,
                        )
                    )
                elif imported_module == "multiprocessing" or imported_module.startswith("multiprocessing."):
                    import_findings.append(
                        EffectScanFinding(
                            kind=EffectKind.EFFECT_UNKNOWN,
                            module=module_name,
                            function="<module>",
                            symbol=imported_module,
                            line=node.lineno,
                        )
                    )
                elif not is_safe_import(imported_module):
                    import_findings.append(
                        EffectScanFinding(
                            kind=EffectKind.EFFECT_UNKNOWN,
                            module=module_name,
                            function="<module>",
                            symbol=imported_module,
                            line=node.lineno,
                        )
                    )

        module_aliases[module_name] = aliases

    direct_findings: dict[str, list[EffectScanFinding]] = {}
    local_edges: set[tuple[str, str]] = set()
    function_nodes: dict[str, tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = {}

    for module_name, (path_text, tree) in parsed.items():
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function_nodes[f"{module_name}.{node.name}"] = (path_text, node)
            elif isinstance(node, ast.ClassDef):
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        function_nodes[
                            f"{module_name}.{node.name}.{member.name}"
                        ] = (path_text, member)

    local_function_names = set(function_nodes)

    for function_key, (path_text, fn) in function_nodes.items():
        module_name = function_key.split(".", 1)[0]
        function_name = function_key.split(".", 1)[1]
        owner_key = function_key.rsplit(".", 1)[0]
        aliases = dict(module_aliases[module_name])
        path_bindings: set[str] = set()

        for node in ast.walk(fn):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported = alias.name
                    aliases[alias.asname or imported.split(".", 1)[0]] = (
                        canonical_local_module(imported) or imported
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    imported = f"{node.module}.{alias.name}"
                    imported_module_target = canonical_local_module(imported)
                    imported_parent = canonical_local_module(node.module)
                    if imported_module_target is not None:
                        aliases[alias.asname or alias.name] = imported_module_target
                    elif imported_parent is not None:
                        aliases[alias.asname or alias.name] = f"{imported_parent}.{alias.name}"
                    else:
                        aliases[alias.asname or alias.name] = imported

        def dotted(expr: ast.expr) -> str | None:
            if isinstance(expr, ast.Name):
                if expr.id in path_bindings:
                    return "Path"
                value = aliases.get(expr.id, expr.id)
                if value in {"pathlib.Path", "Path"}:
                    return "Path"
                return value
            if isinstance(expr, ast.Attribute):
                if isinstance(expr.value, ast.Call):
                    ctor = dotted(expr.value.func)
                    if ctor == "Path":
                        return f"Path.{expr.attr}"
                base = dotted(expr.value)
                if base:
                    if base == "pathlib" and expr.attr == "Path":
                        return "Path"
                    return f"{base}.{expr.attr}"
            return None

        for node in ast.walk(fn):
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = [node.target] if isinstance(node, ast.AnnAssign) else list(node.targets)
            value = node.value
            if not isinstance(value, ast.Call):
                continue
            ctor = dotted(value.func)
            if ctor != "Path":
                continue
            for target in targets:
                if isinstance(target, ast.Name):
                    path_bindings.add(target.id)

        direct_findings.setdefault(function_key, [])
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            symbol = dotted(node.func)
            if not symbol:
                direct_findings[function_key].append(
                    EffectScanFinding(
                        kind=EffectKind.EFFECT_UNKNOWN,
                        module=module_name,
                        function=function_name,
                        symbol="<dynamic-call>",
                        line=node.lineno,
                    )
                )
                continue

            local_target = None
            if symbol in local_function_names:
                local_target = symbol
            elif "." not in symbol:
                candidate = f"{module_name}.{symbol}"
                if candidate in local_function_names:
                    local_target = candidate
            elif symbol.startswith("self.") or symbol.startswith("cls."):
                candidate = f"{owner_key}.{symbol.split('.', 1)[1]}"
                if candidate in local_function_names:
                    local_target = candidate
            if local_target is not None:
                local_edges.add((function_key, local_target))
                continue

            shell_true = any(
                kw.arg == "shell"
                and isinstance(kw.value, ast.Constant)
                and kw.value.value is True
                for kw in node.keywords
            )
            kind = classify(symbol, shell_true=shell_true)
            if kind is not None:
                direct_findings[function_key].append(
                    EffectScanFinding(
                        kind=kind,
                        module=module_name,
                        function=function_name,
                        symbol=symbol,
                        line=node.lineno,
                    )
                )

    propagated: dict[str, list[EffectScanFinding]] = {
        key: list(value) for key, value in direct_findings.items()
    }
    changed = True
    while changed:
        changed = False
        for caller, callee in sorted(local_edges):
            known = {
                (x.kind, x.module, x.function, x.symbol, x.line)
                for x in propagated.setdefault(caller, [])
            }
            for finding in propagated.get(callee, []):
                marker = (
                    finding.kind,
                    finding.module,
                    finding.function,
                    finding.symbol,
                    finding.line,
                )
                if marker not in known:
                    propagated[caller].append(finding)
                    known.add(marker)
                    changed = True

    all_findings = [
        *import_findings,
        *[
            item
            for values in propagated.values()
            for item in values
        ],
    ]
    findings = {
        (item.kind, item.module, item.function, item.symbol, item.line): item
        for item in all_findings
    }
    return EffectScanResult(
        findings=tuple(
            findings[key]
            for key in sorted(
                findings,
                key=lambda x: (x[1], x[2], x[4], x[3], x[0].value),
            )
        ),
        resolved_local_edges=tuple(sorted(local_edges)),
    )
# END G0_REV18_V7_EFFECT_SCANNER_SOURCE_CONTRACT_V1

class ExactOutcomeRecorder:
    def __init__(self):
        self.pre = []
        self.deselected = set()
        self.executed = set()
        self.phases = {}
        self.collection_errors = []
        self.outcomes = {}

    @pytest.hookimpl(tryfirst=True)
    def pytest_collection_modifyitems(self, session, config, items):
        ids = [item.nodeid for item in items]
        if self.pre or len(ids) != len(set(ids)):
            raise RuntimeError("invalid collection snapshot")
        self.pre = ids

    def pytest_deselected(self, items):
        for item in items:
            self.deselected.add(item.nodeid)
            self._terminal(item.nodeid, "DESELECTED")

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append((report.nodeid, str(report.longrepr), "ERROR"))

    def pytest_runtest_logreport(self, report):
        self.executed.add(report.nodeid)
        self.phases.setdefault(report.nodeid, {})[report.when] = report

    def pytest_runtest_logfinish(self, nodeid, location):
        p = self.phases.get(nodeid, {})
        setup, call, teardown = p.get("setup"), p.get("call"), p.get("teardown")
        reports = [r for r in (setup, call, teardown) if r is not None]
        if (setup and setup.failed) or (teardown and teardown.failed):
            outcome = "ERROR"
        elif call and getattr(call, "wasxfail", None) and call.passed:
            outcome = "XPASSED"
        elif (
            call
            and call.failed
            and not getattr(call, "wasxfail", None)
            and isinstance(call.longrepr, str)
            and call.longrepr.startswith("[XPASS(strict)]")
        ):
            outcome = "XPASSED"
        elif any(r.skipped and getattr(r, "wasxfail", None) for r in reports):
            outcome = "XFAILED"
        elif call and call.failed:
            outcome = "FAILED"
        elif any(r.skipped for r in reports):
            outcome = "SKIPPED"
        elif call and call.passed:
            outcome = "PASSED"
        else:
            outcome = "ERROR"
        self._terminal(nodeid, outcome)

    def _terminal(self, nodeid, outcome):
        if nodeid in self.outcomes:
            raise RuntimeError(f"second terminal outcome:{nodeid}")
        self.outcomes[nodeid] = outcome

    def snapshot(self):
        pre = tuple(sorted(self.pre))
        deselected = tuple(sorted(self.deselected))
        executed = tuple(sorted(self.executed))
        missing = set(pre) - set(deselected) - set(executed)
        if missing:
            raise RuntimeError(f"collected without terminal path:{sorted(missing)}")
        return {
            "schema": "gate0-rev18-pytest-recorder.v4",
            "pre_deselection_node_ids": list(pre),
            "deselected_node_ids": list(deselected),
            "executed_node_ids": list(executed),
            "collection_errors": [list(x) for x in sorted(self.collection_errors)],
            "outcomes": dict(sorted(self.outcomes.items())),
        }

ExactOutcomeRecorder.__test__ = False
TestContractError.__test__ = False
