"""Bind the immutable F03 measurement receipt into the Gate-2 decision envelope."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from gate2.decision import DeficitClass, decide

HERE = Path(__file__).resolve().parent
receipt = json.loads((HERE / "measurement.json").read_text(encoding="utf-8"))
preregistration_bytes = (HERE / "preregistration.json").read_bytes()
preregistration_digest = hashlib.sha256(preregistration_bytes).hexdigest()
measurements = receipt["measurements"]
prereg = json.loads(preregistration_bytes)
metric_definitions: dict[str, dict] = {}
for item in prereg["metrics"]:
    metric_rows = [row for row in measurements if row["metric_id"] == item["metric_id"]]
    metric_definitions[item["metric_id"]] = {
        "unit": item["unit"],
        "min": item.get("bound_min", 0),
        "max": item["bound_max"],
        "repetitions": prereg["workload"]["repetitions"],
    }

candidate = receipt["dependencies"]["F02"]
contract = {
    "dependency_heads": receipt["dependencies"],
    "candidate": candidate,
    "preregistration_path": "preregistration.json",
    "preregistration_digest": preregistration_digest,
    "freeze_digest": receipt["preregistration"]["freeze_digest"],
    "workload_digest": receipt["workload_digest"],
    "config_digest": measurements[0]["config_digest"],
    "fault_schedule_digest": measurements[0]["fault_schedule_digest"],
    "metric_definitions": metric_definitions,
    "decision_digest": "0" * 64,
}
observations = []
for measurement in measurements:
    repeat_count = metric_definitions[measurement["metric_id"]]["repetitions"]
    repetitions = range(1, repeat_count + 1) if measurement["status"] == "NOT_OBSERVED" else (measurement["repetition"],)
    for repetition in repetitions:
        observations.append({
        "metric_id": measurement["metric_id"],
        "status": measurement["status"],
        "value": measurement["value"],
        "unit": measurement["unit"],
        "evidence_class": measurement["evidence_class"],
        "carrier_path": measurement["carrier_path"],
        "carrier_sha256": measurement["carrier_sha256"],
        "dependency_id": measurement["dependency_id"],
        "candidate_sha": candidate["sha"],
        "candidate_tree": candidate["tree"],
        "repetition": repetition,
        "dependency_heads": receipt["dependencies"],
        "candidate": candidate,
        "preregistration_digest": preregistration_digest,
        "freeze_digest": contract["freeze_digest"],
        "workload_digest": contract["workload_digest"],
        "config_digest": contract["config_digest"],
        "fault_schedule_digest": contract["fault_schedule_digest"],
    })

by_metric: dict[str, list[dict]] = {key: [] for key in metric_definitions}
for observation in observations:
    by_metric[observation["metric_id"]].append(observation)
decision = decide(
    bounds={key: definition["max"] for key, definition in metric_definitions.items()},
    observations={
        key: [{**row, "dependency_id": "+".join(
            f"H3-{part}" for part in row["dependency_id"].split("+")
        )} for row in rows]
        for key, rows in by_metric.items()
    },
    classification={},
    dependency_heads={f"H3-{key}": value for key, value in receipt["dependencies"].items()},
    freeze_digest=contract["freeze_digest"],
    workload_digest=contract["workload_digest"],
    config_digest=contract["config_digest"],
    fault_schedule_digest=contract["fault_schedule_digest"],
    expected_repetitions={key: definition["repetitions"] for key, definition in metric_definitions.items()},
    evidence_valid=True,
)
contract["decision_digest"] = decision.to_dict()["disposition_digest"]
envelope = {
    "version": "f03-evidence.v1",
    **{key: value for key, value in contract.items() if key != "decision_digest"},
    "decision_digest": contract["decision_digest"],
    "candidate": candidate,
    "observations": observations,
}
(HERE / "evidence-envelope.json").write_text(json.dumps(envelope, sort_keys=True, indent=2) + "\n", encoding="utf-8")
(HERE / "decision-contract.json").write_text(json.dumps(contract, sort_keys=True, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"predicted_disposition": decision.to_dict()["disposition"],
                  "decision_digest": contract["decision_digest"],
                  "preregistration_digest": preregistration_digest}, sort_keys=True))
