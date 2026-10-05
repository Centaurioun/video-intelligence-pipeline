#!/usr/bin/env python3
"""Model-free Gen3 Phase 0 checks; imports no ML framework or model code."""

from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import importlib.util
import json
import pathlib
import platform
import re
import sys

RUN = pathlib.Path(__file__).resolve().parent
REPO = RUN.parents[2]
HARNESS = RUN / "harness.py"
CONFIG = json.loads((RUN / "frozen-config.json").read_text())
MODEL = pathlib.Path(CONFIG["model"]["root"])
SOURCE = HARNESS.read_text()
TREE = ast.parse(SOURCE, filename=str(HARNESS))
SUPERVISOR_SOURCE = (RUN / "supervise_once.py").read_text()
SUPERVISOR_TREE = ast.parse(SUPERVISOR_SOURCE, filename="supervise_once.py")

expected_assets = CONFIG["model"]["processor_assets"]
asset_bytes = {name: (MODEL / name).read_bytes() for name in expected_assets}
asset_hashes = {
    name: hashlib.sha256(content).hexdigest()
    for name, content in asset_bytes.items()
}
expected_weights = CONFIG["model"]["weights_sha256"]
observed_weights = hashlib.sha256((MODEL / "model.safetensors").read_bytes()).hexdigest()
preprocessor_bytes = asset_bytes["preprocessor_config.json"]
preprocessor = json.loads(preprocessor_bytes)
configured_class = preprocessor["image_processor_type"]

calls = [node for node in ast.walk(TREE) if isinstance(node, ast.Call)]
from_pretrained = [
    node for node in calls
    if isinstance(node.func, ast.Attribute) and node.func.attr == "from_pretrained"
]
model_loads = [node for node in from_pretrained if "SiglipModel" in ast.get_source_segment(SOURCE, node.func)]
processor_loads = [node for node in from_pretrained if "SiglipProcessor" in ast.get_source_segment(SOURCE, node.func)]
while_loops = [node for node in ast.walk(TREE) if isinstance(node, ast.While)]
two_eval_loops = [
    node for node in ast.walk(TREE)
    if isinstance(node, ast.For)
    and ast.get_source_segment(SOURCE, node.iter) == "range(2)"
]
supervisor_calls = [node for node in ast.walk(SUPERVISOR_TREE) if isinstance(node, ast.Call)]
popen_calls = [
    node for node in supervisor_calls
    if isinstance(node.func, ast.Attribute) and node.func.attr == "Popen"
]
wait_calls = [
    node for node in supervisor_calls
    if isinstance(node.func, ast.Attribute) and node.func.attr == "wait"
]

transformers_import = SOURCE.index("from transformers import")
network_guard_positions = [
    SOURCE.index("socket.create_connection ="),
    SOURCE.index("socket.getaddrinfo ="),
    SOURCE.index("urllib.request.urlopen ="),
]
configured_assignment = re.search(
    r'configured_image_class\s*=\s*json\.loads\(\s*observed_asset_bytes\["preprocessor_config\.json"\]\s*\)\["image_processor_type"\]',
    SOURCE,
)
runtime_assignment = re.search(
    r'runtime_image_class\s*=\s*type\(processor\.image_processor\)\.\_\_name\_\_',
    SOURCE,
)
runtime_guard = SOURCE.index("if runtime_image_class != expected_runtime_image_class:")
model_load_position = SOURCE.index("SiglipModel.from_pretrained")

versions = {
    name: importlib.metadata.version(name)
    for name in CONFIG["runtime"]["expected_versions"]
    if name != "python"
}
torchvision_spec = importlib.util.find_spec("torchvision")

gen2_harness = (REPO / "docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen2/harness.py").read_text()
gen2_config = json.loads((REPO / "docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen2/frozen-config.json").read_text())
gen2_receipt = json.loads((REPO / "docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen2/receipt.json").read_text())

checks = {
    "python_version": list(sys.version_info[:3]) == CONFIG["runtime"]["python_version_tuple"],
    "platform_identity": {
        "python_version": list(sys.version_info[:3]),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "torchvision_status": "ABSENT" if torchvision_spec is None else "PRESENT",
        "package_versions": versions,
    } == CONFIG["runtime"]["environment_identity"],
    "frozen_config_and_supporting_json_parse": all(
        json.loads(path.read_text()) is not None
        for path in RUN.glob("*.json")
        if path.name != "phase0-static-results.json"
    ),
    "model_root_exact_non_symlink": MODEL.is_dir() and not MODEL.is_symlink(),
    "processor_asset_hashes": asset_hashes == expected_assets,
    "weights_sha256": observed_weights == expected_weights,
    "preprocessor_digest": hashlib.sha256(preprocessor_bytes).hexdigest() == CONFIG["model"]["image_preprocessing_digest"],
    "configured_class_from_immutable_preprocessor_bytes": configured_class == CONFIG["model"]["configured_image_processor_class"] == "SiglipImageProcessor",
    "configured_class_uses_same_hash_verified_bytes": "observed_asset_bytes[\"preprocessor_config.json\"]" in SOURCE and "hashlib.sha256(content).hexdigest()" in SOURCE and "json.loads(\n            observed_asset_bytes[\"preprocessor_config.json\"]\n        )" in SOURCE,
    "package_versions_without_ml_import": versions == {
        name: value for name, value in CONFIG["runtime"]["expected_versions"].items()
        if name != "python"
    },
    "torchvision_absent_without_import": torchvision_spec is None,
    "retry_loop_absent": not while_loops,
    "one_model_load_entrypoint": len(model_loads) == 1,
    "one_processor_load_entrypoint": len(processor_loads) == 1,
    "one_two-evaluation_loop": len(two_eval_loops) == 1,
    "network_guards_before_transformers_import": max(network_guard_positions) < transformers_import,
    "warning_stderr_forwarded_and_python_warnings_unsuppressed": "class _StderrCapture" in SOURCE and "warnings.simplefilter(\"always\")" in SOURCE and "warnings.showwarning = _tee_python_warning" in SOURCE,
    "fallback_warning_required_unsuppressed": "processor_fallback_warning_visible" in SOURCE and "falling back to `SiglipImageProcessorPil`" in SOURCE and "warnings.filterwarnings(\"ignore\"" not in SOURCE,
    "configured_runtime_classes_separate": bool(configured_assignment and runtime_assignment and "SiglipImageProcessor.__name__" not in SOURCE),
    "runtime_class_checked_before_model_load": runtime_guard < model_load_position,
    "process_count_external_to_harness": "MODEL_PROCESS_INVOCATIONS" not in SOURCE and "process-count.json" not in SOURCE and len(popen_calls) == 1 and len(wait_calls) == 1 and not [node for node in ast.walk(SUPERVISOR_TREE) if isinstance(node, ast.While)],
    "gen2_failure_preserved_in_parent_snapshot": gen2_config["generation"] == 2 and gen2_receipt["STATUS"] == "B05_224_PROCESSOR_BINDING_GEN2_FAILED",
    "gen2_bug_static_root_cause_reproduced": "configured_image_class = SiglipImageProcessor.__name__" in gen2_harness and gen2_config["model"]["configured_image_processor_class"] == "SiglipImageProcessor" and gen2_config["model"]["expected_runtime_image_processor_class"] == "SiglipImageProcessorPil",
}

report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "model_process_started": False,
    "ml_frameworks_or_model_imported": False,
    "checks": checks,
    "observed": {
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "package_versions": versions,
        "torchvision": "ABSENT" if torchvision_spec is None else torchvision_spec.origin,
        "configured_image_processor_class_from_preprocessor_config": configured_class,
        "expected_runtime_image_processor_class": CONFIG["model"]["expected_runtime_image_processor_class"],
        "asset_sha256": asset_hashes,
        "weights_sha256": observed_weights,
        "preprocessor_sha256": hashlib.sha256(preprocessor_bytes).hexdigest(),
        "retry_loops": len(while_loops),
        "model_load_entrypoints": len(model_loads),
        "processor_load_entrypoints": len(processor_loads),
        "two_evaluation_loops": len(two_eval_loops),
    },
}
print(json.dumps(report, indent=2, sort_keys=True))
raise SystemExit(0 if all(checks.values()) else 1)
