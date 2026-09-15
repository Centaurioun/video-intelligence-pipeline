"""Permanent negative regressions N34-N44 (Spec §28): run evidence, receipt derivation, identity."""
import copy
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_RUN_EVIDENCE, evidence_digest


def collection(attempt="att-1", candidate="c" * 40, modules=("m_a", "m_b"), outcomes=None,
               extra_records=None):
    outcomes = outcomes or {m: ("PASS", 0) for m in modules}
    records = []
    for m in modules:
        outcome, rc = outcomes[m]
        rec = {"module": m, "phase": "B", "executed": True, "returncode": rc,
               "outcome": outcome, "stdout_sha256": "1" * 64, "stderr_sha256": "2" * 64}
        rec["record_digest"] = _record_digest(attempt, rec)
        records.append(rec)
    if extra_records:
        records.extend(extra_records)
    doc = {"run_id": "gate3-synthetic-implementation", "attempt_id": attempt,
           "idempotency_key": "gate3-synthetic-implementation-suite",
           "candidate_revision": candidate, "records": records}
    doc["evidence_digest"] = evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc)
    return doc


def _record_digest(attempt, rec):
    import hashlib
    payload = {k: rec[k] for k in ("module", "phase", "executed", "returncode", "outcome",
                                   "stdout_sha256", "stderr_sha256")}
    payload["attempt_id"] = attempt
    return hashlib.sha256(authority.canonical_json(payload).encode()).hexdigest()


def manifest(attempt="att-1", candidate="c" * 40, modules_executed=2, tests_passed=2,
             collection_path=None, collection_digest=None):
    inventory = []
    if collection_digest:
        inventory.append(f"{collection_path}:{collection_digest}")
    return {"run_id": "gate3-synthetic-implementation", "attempt_id": attempt,
            "idempotency_key": "gate3-synthetic-implementation-suite",
            "input_revision_refs": [candidate], "policy_decision_refs": [],
            "profile_config_digests": [],
            "tool_runtime_observations": {"modules_executed": modules_executed,
                                          "tests_passed": tests_passed},
            "output_artifact_digests": inventory, "failures": [],
            "resource_evidence_ref": "docs/gate3/evidence/lease-evidence.json"}


class TestN34N35AggregatesAreNotAuthority(unittest.TestCase):
    def test_inflated_pass_count_without_records_is_refused(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(tests_passed=100000), None, 100000)
        self.assertTrue(errs, "a self-reported pass count must not be authoritative")

    def test_consistent_fabricated_aggregate_without_records_is_refused(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(), None, 2)
        self.assertTrue(errs)


class TestN36N37InventoryAndDuplicates(unittest.TestCase):
    def test_n36_record_for_module_absent_from_inventory(self):
        from gate3.receipt import module_execution_errors
        doc = collection(extra_records=[{"module": "not_in_inventory", "phase": "B",
                                         "executed": True, "returncode": 0, "outcome": "PASS",
                                         "stdout_sha256": "1" * 64, "stderr_sha256": "2" * 64,
                                         "record_digest": "0" * 64}])
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n37_duplicate_module_records(self):
        from gate3.receipt import module_execution_errors
        dup = collection(extra_records=[dict(collection()["records"][0])])
        errs = module_execution_errors(dup, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN38N39Staleness(unittest.TestCase):
    def test_n38_wrong_attempt(self):
        from gate3.receipt import module_execution_errors
        errs = module_execution_errors(collection(attempt="other"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n39_stale_collection(self):
        from gate3.receipt import module_execution_errors
        errs = module_execution_errors(collection(attempt="old"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN40N41Tampering(unittest.TestCase):
    def test_n40_record_digest_mismatch(self):
        from gate3.receipt import module_execution_errors
        doc = collection()
        doc["records"][0]["returncode"] = 1
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_n41_collection_evidence_digest_mismatch(self):
        from gate3.receipt import module_execution_errors
        doc = collection()
        doc["candidate_revision"] = "d" * 40
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestN42N43N44Identity(unittest.TestCase):
    def test_n42_aggregate_disagrees_with_derived(self):
        from gate3.receipt import suite_completeness_errors
        errs = suite_completeness_errors(manifest(tests_passed=99), None, 99)
        self.assertTrue(errs)

    def test_n43_cli_attempt_mismatch(self):
        from gate3.receipt import manifest_identity_errors
        errs = manifest_identity_errors(manifest(attempt="runner-att"), candidate_sha="c" * 40,
                                        expected_verifier_attempt_id="receipt-attempt")
        self.assertTrue(errs)

    def test_n44_idempotency_key_is_not_a_candidate_revision(self):
        from gate3.receipt import manifest_identity_errors
        m = manifest()
        m["input_revision_refs"] = ["gate3-synthetic-implementation-suite"]
        errs = manifest_identity_errors(m, candidate_sha="gate3-synthetic-implementation-suite",
                                       expected_verifier_attempt_id="att-1")
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()
