"""Check the complete plan-owned interface inventory against frozen contracts."""
import ast
from pathlib import Path
import re
import subprocess

from gate0.feasibility.macos_stage_b_evidence_constants import (
    load_plan_contract,
    verify_approved_plan_identity,
)
from tests.gate0.unit.evidence_dag_interface_manifest import INTERFACE_MANIFEST


_REPOSITORY = Path(__file__).resolve().parents[3]
_PLAN_PATH = _REPOSITORY / (
    "docs/superpowers/plans/"
    "2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md"
)
_APPROVED_PLAN_BLOB = "aad90adfedd616eee25b8302ce4f937130462bd6"
_SUCCESSOR_PLAN_BLOB = "5770a349b2b052e201d9c49b78092cb41bb38d39"
_SUCCESSOR_SPEC_BLOB = "d3d7a4611e375317e651049bceb345fe0d879744"
_SUCCESSOR_SPEC_PATH = (
    "docs/superpowers/specs/"
    "2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md"
)


def _frozen_blob(blob_id):
    return subprocess.run(
        ("git", "cat-file", "blob", blob_id),
        cwd=_REPOSITORY,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout


def _annotation_text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ast.unparse(node)


def _successor_dataclass_declarations(specification):
    section = specification.split("## 4. Types and identity requirements\n", 1)[1]
    section = section.split("\n## 5. Exact APIs", 1)[0]
    declarations = []
    for code in re.findall(r"```python\s*\n(.*?)\n```", section, re.DOTALL):
        tree = ast.parse(code)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            decorator = next(
                (
                    item for item in node.decorator_list
                    if isinstance(item, ast.Call)
                    and isinstance(item.func, ast.Name)
                    and item.func.id == "dataclass"
                ),
                None,
            )
            if decorator is None:
                continue
            frozen = next(
                (
                    keyword.value.value
                    for keyword in decorator.keywords
                    if keyword.arg == "frozen"
                    and isinstance(keyword.value, ast.Constant)
                ),
                False,
            )
            fields = tuple(
                (item.target.id, _annotation_text(item.annotation))
                for item in node.body
                if isinstance(item, ast.AnnAssign)
                and isinstance(item.target, ast.Name)
            )
            declarations.append((node.name, frozen, fields))
    return declarations


def test_plan_owned_interface_manifest_is_unique_and_complete():
    assert verify_approved_plan_identity(
        _REPOSITORY, _PLAN_PATH, _APPROVED_PLAN_BLOB,
    )
    plan = load_plan_contract(_PLAN_PATH)
    successor_plan = _frozen_blob(_SUCCESSOR_PLAN_BLOB)
    assert f"**Spec:** `{_SUCCESSOR_SPEC_PATH}`" in successor_plan
    successor_types = _successor_dataclass_declarations(
        _frozen_blob(_SUCCESSOR_SPEC_BLOB),
    )
    successor_names = [name for name, _, _ in successor_types]
    assert len(successor_names) == len(set(successor_names)), (
        "frozen successor spec contains duplicate dataclass declarations"
    )

    for section in ("enums", "dataclasses", "callables", "protocols"):
        planned_names = [row["name"] for row in plan.sections[section]]
        assert len(planned_names) == len(set(planned_names)), (
            f"frozen {section} inventory contains duplicate declarations"
        )
        manifest_rows = INTERFACE_MANIFEST[section]
        manifest_names = [row["name"] for row in manifest_rows]
        assert len(manifest_names) == len(set(manifest_names)), (
            f"{section} manifest contains duplicate declarations"
        )
        expected_names = set(planned_names)
        if section == "dataclasses":
            expected_names.update(successor_names)
        assert set(manifest_names) == expected_names, (
            f"{section} manifest is incomplete or contains unplanned declarations"
        )

        if section != "dataclasses":
            assert {row["name"]: row for row in manifest_rows} == {
                row["name"]: row for row in plan.sections[section]
            }, f"{section} declarations differ from the frozen plan"

    plan_dataclasses = {
        row["name"]: row for row in plan.sections["dataclasses"]
    }
    manifest_dataclasses = {
        row["name"]: row for row in INTERFACE_MANIFEST["dataclasses"]
    }
    successor_by_name = {name: (frozen, fields) for name, frozen, fields in successor_types}
    assert len(successor_by_name) == len(successor_types)
    for name, (frozen, fields) in successor_by_name.items():
        row = manifest_dataclasses[name]
        assert row["frozen"] is frozen, f"{name} frozen-state differs from the spec"
        assert tuple((field["name"], field["type"]) for field in row["fields"]) == fields, (
            f"{name} fields or types differ from the frozen successor spec"
        )

    for name, row in plan_dataclasses.items():
        if name not in successor_by_name:
            assert manifest_dataclasses[name] == row, (
                f"{name} differs from the unchanged frozen plan declaration"
            )
