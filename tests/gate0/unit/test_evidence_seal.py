"""Task-7/8 checks for explicit-handoff N4B sealing."""
import ast
import inspect

from gate0.feasibility import macos_stage_b_evidence_seal as seal


def test_seal_api_accepts_only_s7_and_handoff():
    signature = inspect.signature(seal.seal_n4b)
    assert tuple(signature.parameters) == ("s7", "handoff")


def test_sealer_has_no_compatibility_primitive_slot_access():
    tree = ast.parse(inspect.getsource(seal))
    assert not any(isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
                   and node.slice.value == 5 for node in ast.walk(tree))
