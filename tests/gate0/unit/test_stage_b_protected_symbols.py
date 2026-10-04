import ast
import hashlib
from pathlib import Path

MODULE = Path("src/gate0/feasibility/macos_stage_b_network.py")
VERIFIER = Path("scripts/verify-stage-b-sandbox.py")

# Pinned at the owner-approved Phase-A implementation base
# 0ed4ae84fce07aa86d094d4f1e02775e095e93be.
PROTECTED_AST_SHA256 = "a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6"

PROHIBITED_KEYS = (
    "protected_media",
    "provider_cloud",
    "mps_cuda",
    "issue17",
    "gate_promotion",
    "model_mutation",
    "network_extension",
    "system_filtering",
)


def _protected_ast_sha256() -> str:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    parts = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            getattr(t, "id", None) == "DENIAL_ERRNOS" for t in node.targets
        ):
            parts.append(ast.dump(node, annotate_fields=True))
        if isinstance(node, ast.FunctionDef) and node.name == "_is_sandbox_denial":
            parts.append(ast.dump(node, annotate_fields=True))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def test_denial_errnos_and_classifier_are_frozen():
    """errno=8 must never be promoted; these two definitions may not change."""
    assert _protected_ast_sha256() == PROTECTED_AST_SHA256


def test_prohibited_action_tuple_and_exit_code_are_unchanged():
    source = VERIFIER.read_text(encoding="utf-8")
    tree = ast.parse(source)
    found = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            getattr(t, "id", None) == "PROHIBITED" for t in node.targets
        ):
            found = tuple(ast.literal_eval(node.value))
    assert found == PROHIBITED_KEYS
    assert "return 20" in source
