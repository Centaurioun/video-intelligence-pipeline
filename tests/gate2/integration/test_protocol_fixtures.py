"""Valid sealed protocol accepted; every invalid variant rejected."""
import json
import unittest
from pathlib import Path

from gate2.protocol import ProtocolError, ProtocolInputs, check_preconditions
from gate2.schema import SchemaError, load_schema, validate

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "tests/gate2/fixtures/protocol"

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def base_payload():
    return dict(
        workload_identity={"jobs": 4, "stages": 3, "artifact_bytes": 128},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 7, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    )


class TestValidProtocol(unittest.TestCase):
    def test_all_five_fixtures_exist(self):
        for name in ("valid.json", "missing_digest.json", "placeholder.json",
                     "stale_contract.json", "mechanism_preselect.json", "child_network.json"):
            self.assertTrue((FIXTURES / name).is_file(), msg=name)

    def test_valid_fixture_passes_schema_and_preconditions(self):
        sealed = ProtocolInputs(**base_payload()).seal()
        document = load("valid.json")
        document["freeze_digest"] = sealed.freeze_digest
        validate(document, load_schema("preregistration"))
        self.assertTrue(check_preconditions(sealed).all_met)


class TestInvalidProtocols(unittest.TestCase):
    def test_missing_digest_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("missing_digest.json"), load_schema("preregistration"))

    def test_placeholder_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("placeholder.json"), load_schema("preregistration"))

    def test_stale_shared_contract_binding_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("stale_contract.json"), load_schema("preregistration"))

    def test_mechanism_preselecting_fixture_is_rejected_by_the_protocol(self):
        fixture = load("mechanism_preselect.json")
        payload = base_payload() | {"classification_rule": {"note": fixture["change_reason"]}}
        with self.assertRaises(ProtocolError):
            ProtocolInputs(**payload).seal()

    def test_child_network_fixture_names_a_forbidden_egress_surface(self):
        fixture = load("child_network.json")
        payload = base_payload() | {"classification_rule": {"transport": fixture["inputs"]["transport"]}}
        with self.assertRaises(ProtocolError):
            ProtocolInputs(**payload).seal()

    def test_stale_contract_fixture_is_rejected_only_by_the_contract_enum(self):
        valid = load("valid.json")
        stale = load("stale_contract.json")
        differing = {k for k in set(valid) | set(stale) if valid.get(k) != stale.get(k)}
        self.assertEqual(differing, {"shared_contract_blob"})
        with self.assertRaises(SchemaError):
            validate(stale, load_schema("preregistration"))

    def test_placeholder_fixture_is_rejected_by_the_placeholder_rule(self):
        with self.assertRaises(SchemaError) as caught:
            validate(load("placeholder.json"), load_schema("preregistration"))
        self.assertIn("placeholder", str(caught.exception))

    def test_missing_experiment_local_bound_is_rejected_by_preconditions(self):
        sealed = ProtocolInputs(**(base_payload() | {"experiment_bounds": {}})).seal()
        self.assertIn("P5", check_preconditions(sealed).unmet)
