"""Synthetic Root-H Owner witness tests; runnable with stdlib unittest."""

from __future__ import annotations

import importlib.util
import base64
import datetime
import hashlib
import os
import struct
import sys
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HELPER = os.path.join(ROOT, "scripts", "root_h_owner_witness.py")


def load_helper():
    spec = importlib.util.spec_from_file_location("root_h_owner_witness", HELPER)
    if spec is None or spec.loader is None:
        raise AssertionError("Owner witness helper is missing")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _raw_public_key(private_key):
    from cryptography.hazmat.primitives import serialization
    return private_key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _signed_checkpoint(helper, root_private, owner_private, *, version=1,
                       issued_at="2026-10-24T11:00:00Z",
                       expires_at="2026-10-24T12:30:00Z",
                       previous=None, revoked_keys=None, revoked_decisions=None,
                       authorized_decisions=None):
    owner_public = _raw_public_key(owner_private)
    owner_id = hashlib.sha256(owner_public).hexdigest()
    body = {
        "checkpoint_schema": "root-h-checkpoint.v1",
        "checkpoint_version": version,
        "previous_checkpoint_sha256": previous,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "active_keys": [{
            "key_id": owner_id,
            "public_key_b64": base64.b64encode(owner_public).decode("ascii"),
            "not_before": "2026-10-24T10:00:00Z",
            "expires_at": "2026-10-25T10:00:00Z",
            "roles": ["ACCEPTED_AS_MUTATION_BASE"],
        }],
        "revoked_key_ids": sorted(revoked_keys or []),
        "revoked_decision_ids": sorted(revoked_decisions or []),
        "authorized_decisions": dict(authorized_decisions or {}),
    }
    signature = root_private.sign(helper._CHECKPOINT_DOMAIN + helper.canonical_jcs(body))
    root_public = _raw_public_key(root_private)
    anchor = helper.TrustedAnchor(
        hashlib.sha256(root_public).hexdigest(),
        base64.b64encode(root_public).decode("ascii"),
        max_offline_seconds=86400,
        provisioning_verified=True,
    )
    envelope = {
        "format": "root-h-signed-checkpoint.v1",
        "root_key_id": anchor.root_key_id,
        "checkpoint": body,
        "signature_b64": base64.b64encode(signature).decode("ascii"),
    }
    return anchor, envelope


def _synthetic_acceptance(helper, *, decision_overrides=None, revoked=False,
                          now=None):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    helper = helper
    root = Ed25519PrivateKey.generate()
    owner = Ed25519PrivateKey.generate()
    owner_public = _raw_public_key(owner)
    key_id = hashlib.sha256(owner_public).hexdigest()
    intent = {
        "intent_schema": "root-h-consumer-intent.v1",
        "intent_id": "intent-synthetic-1",
        "portfolio_id": "portfolio-1",
        "root_id": "consumer-root",
        "goal_id": "consumer-goal",
        "branch": "execution/consumer",
        "implementation_base_sha": "1" * 40,
        "writer_id": "writer-1",
        "worktree": "/isolated/consumer",
        "candidate_root_id": "candidate-root",
        "candidate_goal_id": "candidate-goal",
        "candidate_branch": "execution/candidate",
        "candidate_commit_sha": "2" * 40,
        "candidate_tree_sha": "3" * 40,
        "source_write_paths": ["scripts/verify-workspace.sh", "tests/scripts/test_verify_workspace_source_authorization.py"],
        "task_scope": "synthetic-only",
        "authority_ids": ["design-1", "grant-1"],
        "created_at": "2026-10-24T10:00:00Z",
    }
    decision = {
        "decision_schema": "root-h-owner-decision.v1",
        "decision_id": "decision-synthetic-1",
        "decision_sequence": 1,
        "action": "ACCEPT",
        "purpose": "ACCEPTED_AS_MUTATION_BASE",
        "consumer_intent_id": intent["intent_id"],
        "consumer_intent_sha256": helper.consumer_intent_digest(intent),
        "candidate_root_id": intent["candidate_root_id"],
        "candidate_goal_id": intent["candidate_goal_id"],
        "candidate_branch": intent["candidate_branch"],
        "candidate_commit_sha": intent["candidate_commit_sha"],
        "candidate_tree_sha": intent["candidate_tree_sha"],
        "consumer_root_id": intent["root_id"],
        "consumer_goal_id": intent["goal_id"],
        "consumer_branch": intent["branch"],
        "implementation_base_sha": intent["implementation_base_sha"],
        "writer_id": intent["writer_id"],
        "source_write_paths": list(intent["source_write_paths"]),
        "issued_at": "2026-10-24T11:00:00Z",
        "not_before": "2026-10-24T11:00:00Z",
        "expires_at": "2026-10-24T12:20:00Z",
        "key_id": key_id,
    }
    decision.update(decision_overrides or {})
    signature = owner.sign(helper.signed_decision_bytes(decision))
    envelope = {"format": "vip-owner-ed25519-v1", "key_id": key_id,
                "decision": decision,
                "signature_b64": base64.b64encode(signature).decode("ascii")}
    record_digest = helper._decision_record_digest(decision, signature)
    anchor, checkpoint = _signed_checkpoint(
        helper, root, owner, authorized_decisions={decision["decision_id"]: record_digest},
        revoked_decisions=[decision["decision_id"]] if revoked else [])
    now = now or datetime.datetime(2026, 10, 24, 12, 0, tzinfo=datetime.timezone.utc)
    trust = helper.validate_checkpoint(anchor, checkpoint, helper.CheckpointFloor(), now)
    requested = {
        "candidate_root_id": intent["candidate_root_id"],
        "candidate_goal_id": intent["candidate_goal_id"],
        "candidate_branch": intent["candidate_branch"],
        "candidate_commit_sha": intent["candidate_commit_sha"],
        "candidate_tree_sha": intent["candidate_tree_sha"],
        "consumer_root_id": intent["root_id"],
        "consumer_goal_id": intent["goal_id"],
        "consumer_branch": intent["branch"],
        "implementation_base_sha": intent["implementation_base_sha"],
        "writer_id": intent["writer_id"],
        "source_write_paths": intent["source_write_paths"],
    }
    return trust, intent, envelope, requested


class OwnerWitnessBehaviorTests(unittest.TestCase):
    def test_helper_exposes_strict_consumer_intent_digest(self):
        """The approved helper must expose canonical intent hashing."""
        helper = load_helper()
        self.assertTrue(callable(helper.parse_strict_json))
        self.assertTrue(callable(helper.canonical_jcs))
        self.assertTrue(callable(helper.consumer_intent_digest))

    def test_owner_decision_jcs_interop_vectors(self):
        helper = load_helper()
        vectors = {
            333333333.33333329: b"333333333.3333333",
            1e30: b"1e+30",
            4.50: b"4.5",
            2e-3: b"0.002",
            1e-27: b"1e-27",
            1e-6: b"0.000001",
            1e-7: b"1e-7",
            1e20: b"100000000000000000000",
            1e21: b"1e+21",
            -0.0: b"0",
            5e-324: b"5e-324",
            2.2250738585072014e-308: b"2.2250738585072014e-308",
            1.7976931348623157e308: b"1.7976931348623157e+308",
        }
        for value, expected in vectors.items():
            with self.subTest(value=value):
                self.assertEqual(helper.canonical_jcs({"n": value}), b'{"n":' + expected + b'}')

    def test_pinned_upstream_es6_float_vectors(self):
        helper = load_helper()
        # Bounded vectors from Trail of Bits rfc8785.py test/test_impl.py,
        # blob 292793f3b17b2a4d066818f466c77490c3b9af35 at commit
        # 7e2d42399207b8ea760242974c5f21bb6d3606fa (Apache-2.0).
        # The upstream 100M-case corpus is intentionally not included.
        vectors = [
            ("0000000000000000", b"0"), ("8000000000000000", b"0"),
            ("0000000000000001", b"5e-324"), ("8000000000000001", b"-5e-324"),
            ("7fefffffffffffff", b"1.7976931348623157e+308"),
            ("ffefffffffffffff", b"-1.7976931348623157e+308"),
            ("4340000000000000", b"9007199254740992"),
            ("c340000000000000", b"-9007199254740992"),
            ("4430000000000000", b"295147905179352830000"),
            ("7fffffffffffffff", None), ("7ff0000000000000", None),
            ("44b52d02c7e14af5", b"9.999999999999997e+22"),
            ("44b52d02c7e14af6", b"1e+23"),
            ("44b52d02c7e14af7", b"1.0000000000000001e+23"),
            ("444b1ae4d6e2ef4e", b"999999999999999700000"),
            ("444b1ae4d6e2ef4f", b"999999999999999900000"),
            ("444b1ae4d6e2ef50", b"1e+21"),
            ("3eb0c6f7a0b5ed8c", b"9.999999999999997e-7"),
            ("3eb0c6f7a0b5ed8d", b"0.000001"),
            ("41b3de4355555553", b"333333333.3333332"),
            ("41b3de4355555554", b"333333333.33333325"),
            ("41b3de4355555555", b"333333333.3333333"),
            ("41b3de4355555556", b"333333333.3333334"),
            ("41b3de4355555557", b"333333333.33333343"),
            ("becbf647612f3696", b"-0.0000033333333333333333"),
            ("43143ff3c1cb0959", b"1424953923781206.2"),
        ]
        for bits, expected in vectors:
            (value,) = struct.unpack(">d", bytes.fromhex(bits))
            with self.subTest(bits=bits):
                if expected is None:
                    with self.assertRaises(helper.WitnessError):
                        helper.canonical_jcs({"n": value})
                else:
                    self.assertEqual(helper.canonical_jcs({"n": value}),
                                     b'{"n":' + expected + b'}')

    def test_jcs_uses_utf16_property_key_order(self):
        helper = load_helper()
        self.assertEqual(
            helper.canonical_jcs({"\ue000": 1, "\U00010000": 2}),
            '{"\U00010000":2,"\ue000":1}'.encode("utf-8"),
        )

    def test_duplicate_json_and_invalid_unicode_are_denied(self):
        helper = load_helper()
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":"\\ud800"}', b'\xff'):
            with self.subTest(raw=raw), self.assertRaises(helper.WitnessError):
                helper.parse_strict_json(raw)
        with self.assertRaises(helper.WitnessError):
            helper.parse_strict_json(b'{"\\ud800\\udc00":1,"\xf0\x90\x80\x80":2}')

    def test_valid_unicode_scalar_uses_canonical_utf8_input(self):
        helper = load_helper()
        raw = '{"value":"𝄞"}'.encode("utf-8")
        parsed = helper.parse_strict_json(raw)
        self.assertEqual(parsed["value"], "\U0001d11e")
        self.assertEqual(helper.canonical_jcs(parsed), raw)

    def test_noncanonical_json_encoding_is_denied(self):
        helper = load_helper()
        for raw in (b'{ "a":1}', b'{"b":2,"a":1}',
                    b'{"value":"\\u0061"}'):
            with self.subTest(raw=raw), self.assertRaises(helper.WitnessError):
                helper.parse_strict_json(raw)

    def test_safe_integer_boundary_values(self):
        helper = load_helper()
        maximum = 2**53 - 1
        for value in (maximum, -maximum):
            with self.subTest(value=value):
                raw = b'{"value":' + str(value).encode("ascii") + b'}'
                self.assertEqual(helper.parse_strict_json(raw)["value"], value)
                self.assertEqual(helper.canonical_jcs({"value": value}), raw)
        for value in (2**53, -(2**53)):
            raw = b'{"value":' + str(value).encode("ascii") + b'}'
            with self.subTest(value=value), self.assertRaises(helper.WitnessError):
                helper.parse_strict_json(raw)
            with self.subTest(canonical=value), self.assertRaises(helper.WitnessError):
                helper.canonical_jcs({"value": value})

    def test_jcs_rejects_unsafe_numbers_and_non_plain_types(self):
        helper = load_helper()
        for value in (float("inf"), float("nan"), "\ud800", {1: "x"}, (1,)):
            with self.subTest(value=repr(value)), self.assertRaises(helper.WitnessError):
                helper.canonical_jcs({"value": value})

    def test_intent_digest_is_canonical_and_non_circular(self):
        helper = load_helper()
        intent = {
            "intent_schema": "root-h-consumer-intent.v1",
            "intent_id": "intent-1",
            "portfolio_id": "portfolio-1",
            "root_id": "root-1",
            "goal_id": "goal-1",
            "branch": "execution/example",
            "implementation_base_sha": "1" * 40,
            "writer_id": "writer-1",
            "worktree": "/isolated/worktree",
            "candidate_root_id": "candidate-root",
            "candidate_goal_id": "candidate-goal",
            "candidate_branch": "execution/candidate",
            "candidate_commit_sha": "2" * 40,
            "candidate_tree_sha": "3" * 40,
            "source_write_paths": ["scripts/a.py", "tests/a.py"],
            "task_scope": "synthetic-only",
            "authority_ids": ["design-1", "grant-1"],
            "created_at": "2026-10-24T00:00:00Z",
        }
        reordered = dict(reversed(list(intent.items())))
        self.assertEqual(helper.consumer_intent_digest(intent), helper.consumer_intent_digest(reordered))
        self.assertEqual(len(helper.consumer_intent_digest(intent)), 64)
        self.assertEqual(len(intent["candidate_commit_sha"]), 40)
        with self.assertRaises(helper.WitnessError):
            helper.consumer_intent_digest({**intent, "decision_ref": "cycle"})
        with self.assertRaises(helper.WitnessError):
            helper.consumer_intent_digest({**intent, "source_write_paths": ["scripts/../secret"]})
        with self.assertRaises(helper.WitnessError):
            helper.consumer_intent_digest({**intent, "source_write_paths": ["scripts/*"]})
        with self.assertRaises(helper.WitnessError):
            helper.consumer_intent_digest({**intent, "branch": "execution//bad"})

    def test_checkpoint_signature_and_chain_are_verified(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        helper = load_helper()
        root = Ed25519PrivateKey.generate()
        owner = Ed25519PrivateKey.generate()
        anchor, envelope = _signed_checkpoint(helper, root, owner)
        now = datetime.datetime(2026, 10, 24, 12, 0, tzinfo=datetime.timezone.utc)
        state = helper.validate_checkpoint(anchor, envelope, helper.CheckpointFloor(), now)
        self.assertEqual(state.checkpoint_version, 1)
        self.assertEqual(state.root_key_id, anchor.root_key_id)
        bad = {**envelope, "signature_b64": base64.b64encode(b"x" * 64).decode("ascii")}
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(anchor, bad, helper.CheckpointFloor(), now)

    def test_admin_replaced_anchor_and_root_substitution_are_denied(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        helper = load_helper()
        root = Ed25519PrivateKey.generate()
        owner = Ed25519PrivateKey.generate()
        anchor, envelope = _signed_checkpoint(helper, root, owner)
        replacement = Ed25519PrivateKey.generate().public_key()
        from cryptography.hazmat.primitives import serialization
        wrong = replacement.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        untrusted_anchor = helper.TrustedAnchor(hashlib.sha256(wrong).hexdigest(),
            base64.b64encode(wrong).decode("ascii"), provisioning_verified=True)
        now = datetime.datetime(2026, 10, 24, 12, 0, tzinfo=datetime.timezone.utc)
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(untrusted_anchor, envelope, helper.CheckpointFloor(), now)
        rotated = {**envelope, "root_key_id": untrusted_anchor.root_key_id}
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(anchor, rotated, helper.CheckpointFloor(), now)

    def test_checkpoint_expiry_rollback_and_clock_uncertainty_fail_closed(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        helper = load_helper()
        root = Ed25519PrivateKey.generate()
        owner = Ed25519PrivateKey.generate()
        anchor, expired = _signed_checkpoint(helper, root, owner,
            issued_at="2026-10-24T09:00:00Z", expires_at="2026-10-24T10:00:00Z")
        now = datetime.datetime(2026, 10, 24, 12, 0, tzinfo=datetime.timezone.utc)
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(anchor, expired, helper.CheckpointFloor(), now)
        anchor, valid = _signed_checkpoint(helper, root, owner)
        floor = helper.CheckpointFloor(4, "a" * 64)
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(anchor, valid, floor, now)
        with self.assertRaises(helper.WitnessError):
            helper.validate_checkpoint(anchor, valid, helper.CheckpointFloor(),
                                       datetime.datetime(2026, 10, 24, 12, 0))

    def test_owner_signature_correct_scope_positive_synthetic(self):
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        verified = helper.verify_owner_decision(trust, intent, envelope, requested)
        self.assertEqual(verified.decision_id, "decision-synthetic-1")
        self.assertEqual(verified.candidate_commit_sha, "2" * 40)

    def test_free_text_owner_reference_without_signature_is_denied(self):
        helper = load_helper()
        trust, intent, _, requested = _synthetic_acceptance(helper)
        unsigned = {"issuer_id": "portfolio-owner", "issuer_decision_ref": "looks-accepted"}
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, unsigned, requested)

    def test_decision_replay_to_wrong_consumer_is_denied(self):
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        other = dict(intent)
        other["root_id"] = "different-consumer"
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, other, envelope, requested)
        wrong_requested = {**requested, "writer_id": "different-writer"}
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, envelope, wrong_requested)

    def test_tampered_tree_paths_or_intent_are_denied(self):
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        tampered = dict(envelope)
        tampered["decision"] = {**envelope["decision"], "candidate_tree_sha": "4" * 40}
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, tampered, requested)
        tampered = dict(envelope)
        tampered["decision"] = {**envelope["decision"],
                                "source_write_paths": ["scripts/extra.py"]}
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, tampered, requested)
        other_intent = dict(intent)
        other_intent["candidate_tree_sha"] = "4" * 40
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, other_intent, envelope, requested)
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, envelope,
                                         {**requested, "extra_scope": True})

    def test_revoked_or_expired_owner_decision_is_denied(self):
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper, revoked=True)
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, envelope, requested)
        expired = datetime.datetime(2026, 10, 24, 12, 21, tzinfo=datetime.timezone.utc)
        trust, intent, envelope, requested = _synthetic_acceptance(helper, now=expired)
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(trust, intent, envelope, requested)

    def test_unsealed_or_mutable_trust_state_is_denied(self):
        helper = load_helper()
        fake = helper.VerifiedTrustState(
            "a" * 64, 1, "b" * 64, datetime.datetime.now(datetime.timezone.utc),
            datetime.datetime.now(datetime.timezone.utc),
            datetime.datetime.now(datetime.timezone.utc), {}, frozenset(),
            frozenset(), {})
        with self.assertRaises(helper.WitnessError):
            helper.verify_owner_decision(fake, {}, {}, {})
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        with self.assertRaises(TypeError):
            trust.active_keys["x"] = {}

    def test_live_witness_rejects_caller_asserted_anchor_and_clock(self):
        """Synthetic keys, asserted provisioning, time and floor are not live trust."""
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        with self.assertRaisesRegex(
                helper.WitnessError,
                "independent Owner trust anchor and verifier integrity unavailable"):
            helper.validate_live_owner_decision_witness(
                trust, intent, envelope, requested)

    def test_missing_provisioning_evidence_is_denied(self):
        from dataclasses import replace
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        helper = load_helper()
        root = Ed25519PrivateKey.generate()
        owner = Ed25519PrivateKey.generate()
        anchor, envelope = _signed_checkpoint(helper, root, owner)
        unprovisioned = replace(anchor, provisioning_verified=False)
        now = datetime.datetime(2026, 10, 24, 12, 0, tzinfo=datetime.timezone.utc)
        with self.assertRaisesRegex(helper.WitnessError, "trust anchor is not verified"):
            helper.validate_checkpoint(
                unprovisioned, envelope, helper.CheckpointFloor(), now)

    def test_mutable_or_replayed_floor_cannot_establish_live_trust(self):
        """Caller-controlled floor state is test input, never a live proof."""
        from dataclasses import FrozenInstanceError
        helper = load_helper()
        trust, intent, envelope, requested = _synthetic_acceptance(helper)
        floor = helper.CheckpointFloor()
        with self.assertRaises(FrozenInstanceError):
            floor.highest_seen_version = 8
        with self.assertRaisesRegex(
                helper.WitnessError,
                "independent Owner trust anchor and verifier integrity unavailable"):
            helper.validate_live_owner_decision_witness(
                trust, intent, envelope, requested)


if __name__ == "__main__":
    unittest.main()
