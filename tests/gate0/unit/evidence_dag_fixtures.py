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


# ==========================================================================
# Task 2 -- project-owned Mach-O parser fixtures and structural case families
#
# These helpers are derived only from the approved plan's plan-owned inventory
# and the frozen Revision-18 specification tables.  No host inspection, no
# external parser and no otool//usr/bin/file call occurs anywhere below.
# ==========================================================================

import struct as _struct

from gate0.feasibility.macos_stage_b_evidence_macho import (
    MACHO_CPU_TYPE_ARM64,
    MACHO_LOAD_COMMAND_STRUCTURE_V1,
)

_MACHO_MAGIC_64 = 0xFEEDFACF
_MACHO_SUPPORTED_THIN = b"\xcf\xfa\xed\xfe"
_MACHO_FAT32_MAGIC = b"\xca\xfe\xba\xbe"
_MACHO_FAT64_MAGIC = b"\xca\xfe\xba\xbf"


def make_thin_arm64(*, ncmds: int, commands: bytes, filetype: int = 2, flags: int = 0,
                    reserved: int = 0, cpusubtype: int = 0) -> bytes:
    """Build the minimal supported thin MH_MAGIC_64 little-endian ARM64 image."""
    header = _struct.pack(
        "<IIIIIIII", _MACHO_MAGIC_64, MACHO_CPU_TYPE_ARM64, cpusubtype, filetype,
        ncmds, len(commands), flags, reserved,
    )
    return header + commands


def _u32(value: int) -> bytes:
    return _struct.pack("<I", value)


def _command_prefix(value: int, size: int) -> bytearray:
    return bytearray(_struct.pack("<II", value, size))


def _build_command(value: int) -> bytes:
    row = MACHO_LOAD_COMMAND_STRUCTURE_V1[value]
    if value == 0x00000001:  # LC_SEGMENT, SEGMENT32, nsects=0
        return bytes(_command_prefix(value, 56) + b"\x00" * 48)
    if value == 0x00000019:  # LC_SEGMENT_64, nsects=0
        return bytes(_command_prefix(value, 72) + b"\x00" * 64)
    if value == 0x00000032:  # LC_BUILD_VERSION, ntools=0
        return bytes(_command_prefix(value, 24) + b"\x00" * 16)
    if value in (0x00000004, 0x00000005):  # LC_THREAD / LC_UNIXTHREAD, zero blocks
        return bytes(_command_prefix(value, 8))
    if row.string_offset_at is not None:
        # Exact lc_str law: the offset is fixed, the name starts immediately after
        # the fixed fields, NUL-terminates, and every remaining byte is zero.
        # The payload is chosen so the total command size is an exact 8-byte
        # multiple with the declared zero terminal padding.
        name = b"/usr/lib/dyld" if row.fixed_bytes == 12 else b"/usr/lib/libSystem.B.dylib"
        # Compute the exact command size first, then add only the minimal zero
        # terminal padding needed to reach it.
        total = ((row.fixed_bytes + len(name) + 1 + 7) // 8) * 8
        payload = name + b"\x00" + b"\x00" * (total - row.fixed_bytes - len(name) - 1)
        body = bytearray(total)
        body[0:4] = _u32(value)
        body[4:8] = _u32(len(body))
        body[row.string_offset_at:row.string_offset_at + 4] = _u32(row.fixed_bytes)
        body[row.fixed_bytes:] = payload
        return bytes(body)
    if row.string_count_at is not None:  # LC_LINKER_OPTION, count=1
        option = b"-framework\x00"
        total = ((row.fixed_bytes + len(option) + 7) // 8) * 8
        payload = option + b"\x00" * (total - row.fixed_bytes - len(option))
        body = bytearray(total)
        body[0:4] = _u32(value)
        body[4:8] = _u32(len(body))
        body[row.string_count_at:row.string_count_at + 4] = _u32(1)
        body[row.fixed_bytes:] = payload
        return bytes(body)
    if row.string_table:  # LC_IDENT, empty optional table
        return bytes(_command_prefix(value, row.fixed_bytes))
    # Fixed structure plus any declared trailing zero alignment padding.
    size = row.fixed_bytes
    if row.reserved_offsets:
        size = max(size, row.reserved_offsets[0] + 4)
    size = ((size + 7) // 8) * 8
    return bytes(_command_prefix(value, size) + b"\x00" * (size - 8))


def build_minimal_command_fixture(command_value: int) -> bytes:
    """Return the minimal valid accepted command; reject an unlisted numeric value."""
    if command_value not in MACHO_LOAD_COMMAND_STRUCTURE_V1:
        raise ValueError(f"not an accepted structural command:0x{command_value:08x}")
    return _build_command(command_value)


def _minimal_command_variant(command_value: int, variant: str) -> bytes:
    """Return a deliberately invalid variant carrying exactly one atomic structural defect."""
    row = MACHO_LOAD_COMMAND_STRUCTURE_V1[command_value]
    valid = _build_command(command_value)
    if variant == "UNDERSIZED":
        # Declare the global 8-byte minimum.  For every row whose declared minimum is
        # larger, that minimum structure is genuinely absent; the thread rows have a
        # true 8-byte zero-block minimum, so their minimal form is not a defect.
        return bytes(_command_prefix(command_value, 8))
    if variant == "FORMULA_OR_TRAILING":
        body = bytearray(valid + b"\x00" * 8)
        body[4:8] = _u32(len(body))
        return bytes(body)
    if variant == "NONZERO_RESERVED_OR_PADDING":
        defective = bytearray(valid)
        if row.reserved_offsets:
            defect = row.reserved_offsets[0]
        else:
            defect = row.fixed_bytes + valid[row.fixed_bytes:].find(b"\x00") + 1
        if defect >= len(defective):
            raise TestContractError(f"no reserved or padding byte for 0x{command_value:08x}")
        defective[defect] = 0x01
        return bytes(defective)
    raise ValueError(f"unknown structural variant:{variant}")


@dataclass(frozen=True)
class CommandExerciseResult:
    """Observed outcome of exercising one command fixture through the production parser."""
    accepted: bool
    dependency_edges: tuple = ()
    failure_code: object = None


def _is_rejected_policy_row(command_bytes: bytes) -> bool:
    """True when the numeric value is unlisted or a listed REJECT_UNSUPPORTED row."""
    from gate0.feasibility.macos_stage_b_evidence_macho import (
        MACHO_LOAD_COMMAND_POLICY_V1, _REJECT_UNSUPPORTED,
    )
    if len(command_bytes) < 4:
        return False
    value = _struct.unpack_from("<I", bytes(command_bytes), 0)[0]
    for row_value, _name, disposition in MACHO_LOAD_COMMAND_POLICY_V1:
        if row_value == value:
            return disposition is _REJECT_UNSUPPORTED
    # Any numeric value absent from the closed table is automatically rejected.
    return True


def exercise_command_fixture(command_bytes: bytes) -> CommandExerciseResult:
    """Wrap one command in one minimal thin arm64 image and invoke production parser.

    An unlisted or rejected numeric command value is a policy rejection and is
    propagated as the governed ``EvidenceDagError``.  A malformed row of the accepted
    structural table is an observed structural failure and is reported in the result.
    """
    c = _constants()
    command_bytes = bytes(command_bytes)
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_NATIVE_CONTAINER_PARSE_V1
    image = make_thin_arm64(ncmds=1, commands=command_bytes)
    try:
        parsed = MACHO_NATIVE_CONTAINER_PARSE_V1(image)
    except c.EvidenceDagError:
        if _is_rejected_policy_row(command_bytes):
            raise
        return CommandExerciseResult(
            accepted=False,
            dependency_edges=(),
            failure_code=c.EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID,
        )
    return CommandExerciseResult(
        accepted=True,
        dependency_edges=parsed.dependency_edges,
        failure_code=None,
    )


ACCEPTED_COMMAND_VALUES = tuple(sorted(MACHO_LOAD_COMMAND_STRUCTURE_V1))


def evidence_command_policy_table():
    """The closed 54-row numeric policy table, for oracle assertions."""
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_LOAD_COMMAND_POLICY_V1
    return MACHO_LOAD_COMMAND_POLICY_V1


def evidence_command_structure_table():
    """The closed 43-row accepted structural table, for oracle assertions."""
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_LOAD_COMMAND_STRUCTURE_V1
    return MACHO_LOAD_COMMAND_STRUCTURE_V1


def _rejected_from_policy():
    from gate0.feasibility.macos_stage_b_evidence_constants import LoadCommandDisposition
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_LOAD_COMMAND_POLICY_V1
    return tuple(sorted(
        value for value, _, disposition in MACHO_LOAD_COMMAND_POLICY_V1
        if disposition is LoadCommandDisposition.REJECT_UNSUPPORTED
    ))


REJECTED_COMMAND_VALUES = _rejected_from_policy()

_STRUCTURAL_VARIANTS = ("VALID", "UNDERSIZED", "FORMULA_OR_TRAILING")


@dataclass(frozen=True)
class StructuralCommandCase:
    case_id: str
    command_value: int
    variant: str
    expected_accepted: bool


def _structural_command_cases():
    cases = []
    for value in ACCEPTED_COMMAND_VALUES:
        row = MACHO_LOAD_COMMAND_STRUCTURE_V1[value]
        for variant in _STRUCTURAL_VARIANTS:
            # The thread rows declare a true 8-byte zero-block minimum, LC_IDENT
            # permits its optional bounded string table to be absent, and one extra
            # all-zero 8-byte unit is itself normatively valid for a variable-length
            # row (an empty thread block, an empty NUL-terminated string sequence, or
            # a counted-string payload plus its zero alignment padding).
            variable = (row.thread_blocks or row.string_table
                        or row.string_count_at is not None
                        or row.string_offset_at is not None)
            expected = (variant == "VALID") or (
                variant == "UNDERSIZED"
                and (row.thread_blocks or row.string_table)) or (
                variant == "FORMULA_OR_TRAILING" and variable)
            cases.append(StructuralCommandCase(
                f"0x{value:08x}-{variant}", value, variant, expected))
        if row.reserved_offsets or row.string_offset_at is not None or row.string_count_at is not None:
            cases.append(StructuralCommandCase(
                f"0x{value:08x}-NONZERO_RESERVED_OR_PADDING", value,
                "NONZERO_RESERVED_OR_PADDING", False))
    return tuple(cases)


STRUCTURAL_COMMAND_CASES = _structural_command_cases()


def build_structural_case_bytes(case: StructuralCommandCase) -> bytes:
    if case.variant == "VALID":
        return _build_command(case.command_value)
    return _minimal_command_variant(case.command_value, case.variant)


# --------------------------------------------------------------------------
# Header64 policy rows (TABLE-MACHO-HEADER64-V1)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Header64Case:
    case_id: str
    fixture_id: str
    expected_success: bool


def _header64_image(fixture_id: str) -> bytes:
    if fixture_id == "BASELINE":
        return make_thin_arm64(ncmds=0, commands=b"")
    if fixture_id == "SUBTYPE_V8":
        return make_thin_arm64(ncmds=0, commands=b"", cpusubtype=1)
    if fixture_id == "SHORT":
        return make_thin_arm64(ncmds=0, commands=b"")[:31]
    if fixture_id == "WRONG_MAGIC":
        image = bytearray(make_thin_arm64(ncmds=0, commands=b""))
        image[0:4] = b"\xce\xfa\xed\xfe"
        return bytes(image)
    if fixture_id == "WRONG_CPUTYPE":
        image = bytearray(make_thin_arm64(ncmds=0, commands=b""))
        image[4:8] = _u32(0x01000007)
        return bytes(image)
    if fixture_id == "UNSUPPORTED_SUBTYPE":
        return make_thin_arm64(ncmds=0, commands=b"", cpusubtype=2)
    if fixture_id == "UNKNOWN_SUBTYPE":
        return make_thin_arm64(ncmds=0, commands=b"", cpusubtype=0x80000000)
    if fixture_id == "REGION_OVERRUN":
        return make_thin_arm64(ncmds=0, commands=b"", reserved=0)[:32] + b""
    if fixture_id == "DECODE_ONLY_FIELDS":
        return make_thin_arm64(ncmds=0, commands=b"", filetype=0xDEADBEEF,
                               flags=0xFFFFFFFF, reserved=0x12345678)
    raise ValueError(f"unknown header64 fixture:{fixture_id}")


HEADER64_CASES = (
    Header64Case("ROW01", "BASELINE", True),
    Header64Case("ROW02", "SUBTYPE_V8", True),
    Header64Case("ROW03", "DECODE_ONLY_FIELDS", True),
    Header64Case("ROW04", "SHORT", False),
    Header64Case("ROW05", "WRONG_MAGIC", False),
    Header64Case("ROW06", "WRONG_CPUTYPE", False),
    Header64Case("ROW07", "UNSUPPORTED_SUBTYPE", False),
    Header64Case("ROW08", "UNKNOWN_SUBTYPE", False),
)


def execute_header64_case(case: Header64Case) -> bool:
    """Return the raw observed Header64 acceptance; the expectation stays in the oracle."""
    c = _constants()
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_NATIVE_CONTAINER_PARSE_V1
    try:
        MACHO_NATIVE_CONTAINER_PARSE_V1(_header64_image(case.fixture_id))
    except c.EvidenceDagError:
        return False
    return True


# --------------------------------------------------------------------------
# FAT outer-grammar cases
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class FatStructureCase:
    case_id: str
    fixture_id: str
    expected_success: bool


def _fat32_slice(payload: bytes, *, offset=None, size=None, align=2,
                 cputype=MACHO_CPU_TYPE_ARM64, cpusubtype=0) -> dict:
    entry = {
        "cputype": cputype, "cpusubtype": cpusubtype, "offset": offset,
        "size": size if size is not None else len(payload), "align": align,
    }
    return {"payload": payload, "entry": entry}


def _assemble_fat(magic: bytes, entries) -> bytes:
    is64 = magic == _MACHO_FAT64_MAGIC
    entry_size = 32 if is64 else 20
    metadata_end = 8 + len(entries) * entry_size
    resolved = []
    for item in entries:
        entry = dict(item["entry"])
        if entry["offset"] is None:
            entry["offset"] = metadata_end + sum(len(x["payload"]) for x in resolved)
        resolved.append({"payload": item["payload"], "entry": entry})
    header = bytearray(magic + _struct.pack(">I", len(resolved)))
    for item in resolved:
        entry = item["entry"]
        if is64:
            header += _struct.pack(
                ">IIQQII", entry["cputype"], entry["cpusubtype"],
                entry["offset"], entry["size"], entry["align"],
                entry.get("reserved", 0))
        else:
            header += _struct.pack(
                ">IIIII", entry["cputype"], entry["cpusubtype"],
                entry["offset"], entry["size"], entry["align"])
    body = bytearray(header)
    for item in resolved:
        offset = item["entry"]["offset"]
        if offset > len(body):
            body += b"\x00" * (offset - len(body))
        if offset == len(body):
            body += item["payload"]
    return bytes(body)


def _fat_fixture(fixture_id: str) -> bytes:
    good = make_thin_arm64(ncmds=0, commands=b"")
    if fixture_id == "SUPPORTED_SINGLE_ARM64":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good)])
    if fixture_id == "TRUNCATED_METADATA":
        return _MACHO_FAT32_MAGIC + _struct.pack(">I", 1)
    if fixture_id == "ZERO_SIZE":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good, size=0)])
    if fixture_id == "MATH_BOUNDS":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good, size=0xFFFFFFF0)])
    if fixture_id == "OVERLAP":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [
            _fat32_slice(good), _fat32_slice(good + b"\x00" * 8),
        ])
    if fixture_id == "ALIGN_RANGE":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good, align=64)])
    if fixture_id == "ALIGN_OFFSET":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good, offset=28, align=3)])
    if fixture_id == "FAT64_RESERVED":
        item = _fat32_slice(good)
        item["entry"]["reserved"] = 7
        return _assemble_fat(_MACHO_FAT64_MAGIC, [item])
    if fixture_id == "INNER_OUTER_MISMATCH":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good, cpusubtype=1)])
    if fixture_id == "OPAQUE_NONSELECTED":
        opaque = b"\xff" * 32
        return _assemble_fat(_MACHO_FAT32_MAGIC, [
            _fat32_slice(good),
            _fat32_slice(opaque, cputype=0x01000007, cpusubtype=3, align=2),
        ])
    if fixture_id == "GAPS":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [
            _fat32_slice(good),
            _fat32_slice(good + b"\x00" * 16, cputype=0x01000007, cpusubtype=3, align=4),
        ])
    if fixture_id == "TRAILING_BYTES":
        return _assemble_fat(_MACHO_FAT32_MAGIC, [_fat32_slice(good)]) + b"\x00" * 24
    raise ValueError(f"unknown fat fixture:{fixture_id}")


FAT_STRUCTURE_CASES = (
    FatStructureCase("TRUNCATED_METADATA", "TRUNCATED_METADATA", False),
    FatStructureCase("ZERO_SIZE", "ZERO_SIZE", False),
    FatStructureCase("MATH_BOUNDS", "MATH_BOUNDS", False),
    FatStructureCase("OVERLAP", "OVERLAP", False),
    FatStructureCase("ALIGN_RANGE", "ALIGN_RANGE", False),
    FatStructureCase("ALIGN_OFFSET", "ALIGN_OFFSET", False),
    FatStructureCase("FAT64_RESERVED", "FAT64_RESERVED", False),
    FatStructureCase("INNER_OUTER_MISMATCH", "INNER_OUTER_MISMATCH", False),
    FatStructureCase("OPAQUE_NONSELECTED", "OPAQUE_NONSELECTED", True),
    FatStructureCase("GAPS", "GAPS", True),
    FatStructureCase("TRAILING_BYTES", "TRAILING_BYTES", True),
    FatStructureCase("SUPPORTED_SINGLE_ARM64", "SUPPORTED_SINGLE_ARM64", True),
)


def execute_fat_structure_case(case: FatStructureCase) -> bool:
    """Return the raw observed FAT acceptance; the expectation stays in the oracle."""
    c = _constants()
    from gate0.feasibility.macos_stage_b_evidence_macho import MACHO_NATIVE_CONTAINER_PARSE_V1
    try:
        MACHO_NATIVE_CONTAINER_PARSE_V1(_fat_fixture(case.fixture_id))
    except c.EvidenceDagError:
        return False
    return True
