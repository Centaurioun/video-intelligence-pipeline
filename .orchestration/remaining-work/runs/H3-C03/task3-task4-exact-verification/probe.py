from __future__ import annotations
import json
import multiprocessing as mp
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path('tests/vip_fvs/unit').resolve()))
import test_enumeration_store as store_tests
import test_source_view_and_policy as policy_tests
from vip_fvs import enumeration_contracts as contracts
from vip_fvs.enumeration_store import EnumerationStore
from vip_fvs.scope_enumeration_policy import ScopePolicyRefused, resolve_scope_policy
from vip_fvs.source_scope_view import SourceScopeViewRefused, STABILITY_LEASE_SUPPORTED, resolve_stable_source_view


def race_store(root):
    raw = store_tests.synthetic_registry()
    loaded = store_tests.load_synthetic(raw)
    store_tests.enumeration_store_module.load_production_registry = lambda *_args, **_kwargs: loaded
    return EnumerationStore(Path(root) / 'store', release_pin=store_tests.TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest), authenticated_writer_provider=lambda: 'synthetic-issuer-1')

def cross_process_worker(root, revocation, barrier, queue):
    store = race_store(root)
    barrier.wait(timeout=10)
    try:
        store.put_revocation(revocation)
        queue.put(('success', revocation.revocation_id))
    except ValueError as exc:
        queue.put(('refusal', str(exc)))


def main():
    result = {'typed_identity': {}, 'immutable_snapshot_policy_allow': False,
              'public_put_revocation_policy_refusal': None, 'revocation_records': None,
              'authority_events': None, 'fresh_store_status': None,
              'fabricated_lease_refused_before_store': False,
              'stability_lease_supported': STABILITY_LEASE_SUPPORTED,
              'member_enumeration_calls': 0, 'cross_process_race': {}}
    for kind, expected in store_tests.enumeration_store_module._TYPED_IDENTITY_FIELDS.items():
        actual = store_tests.enumeration_store_module._typed_identity_field(kind)
        assert actual == expected
        result['typed_identity'][kind] = actual

    with tempfile.TemporaryDirectory(prefix='c03-exact-probe-') as temp:
        root = Path(temp)
        adapter, view = policy_tests._view()
        store = policy_tests.SyntheticStore(root / 'policy')
        decision = policy_tests._issue(store, view)
        resolved = resolve_scope_policy(decision.decision_id, store, expected_view=view)
        assert resolved.decision.decision == 'ALLOW'
        result['immutable_snapshot_policy_allow'] = True
        body = {
            'schema_version': contracts.REVOCATION_SCHEMA,
            'revocation_id': store_tests.authority_id('policy-revocation', '98001'),
            'decision_id': decision.decision_id,
            'decision_digest': decision.decision_digest,
            'issuer_id': policy_tests.ISSUER,
            'revoked_at': '2026-10-05T11:00:00.000000Z',
            'reason_code': 'POLICY_WITHDRAWN',
        }
        revocation = contracts.RevocationRecord(**body, revocation_digest=contracts.canonical_digest(body))
        store.put_revocation(revocation)
        fresh = policy_tests.SyntheticStore(root / 'policy')
        result['fresh_store_status'] = fresh.get_revocation_status(decision.decision_id)
        try:
            resolve_scope_policy(decision.decision_id, fresh, expected_view=view)
        except ScopePolicyRefused as exc:
            result['public_put_revocation_policy_refusal'] = exc.code
        assert result['fresh_store_status'] == 'REVOKED'
        assert result['public_put_revocation_policy_refusal'] == 'DECISION_REVOKED'
        records = list((root / 'policy' / 'records').glob('*.json'))
        events = list((root / 'policy' / 'authority-events').glob('*.json'))
        result['revocation_records'] = sum(json.loads(p.read_text()).get('schema_version') == contracts.REVOCATION_SCHEMA for p in records)
        result['authority_events'] = sum(json.loads(p.read_text()).get('kind') == 'revocation' for p in events)
        assert result['revocation_records'] == result['authority_events'] == 1
        result['member_enumeration_calls'] += adapter.enumeration_calls

        class NoTouchStore:
            def __getattr__(self, name):
                raise AssertionError('store interaction before lease refusal: ' + name)
        forged = policy_tests.TrapAdapter(token='snapshot:forged', proof_kind='STABILITY_LEASE', proof_ref='stability-lease:forged')
        try:
            stable = resolve_stable_source_view(forged, source_scope_id=forged.scope)
            resolve_scope_policy('decision:unused', NoTouchStore(), expected_view=stable)
        except SourceScopeViewRefused:
            result['fabricated_lease_refused_before_store'] = True
        assert result['fabricated_lease_refused_before_store']
        result['member_enumeration_calls'] += forged.enumeration_calls

        # Two independent processes race on one shared decision using distinct revocation IDs.
        race_root = root / 'cross-process'
        first = race_store(race_root)
        decision2 = store_tests.policy_decision(store_tests.authority_id('scope-policy', '98002'))
        first.put_policy_decision(decision2)
        revocations = [
            store_tests.revocation_record(decision2, store_tests.authority_id('policy-revocation', '98003')),
            store_tests.revocation_record(decision2, store_tests.authority_id('policy-revocation', '98004')),
        ]
        ctx = mp.get_context('fork')
        barrier = ctx.Barrier(2)
        queue = ctx.Queue()
        processes = [ctx.Process(target=cross_process_worker, args=(str(race_root), rev, barrier, queue)) for rev in revocations]
        for process in processes: process.start()
        for process in processes: process.join(15)
        assert all(not process.is_alive() for process in processes), 'cross-process race hung'
        assert all(process.exitcode == 0 for process in processes), [p.exitcode for p in processes]
        outcomes = [queue.get(timeout=3) for _ in processes]
        final = race_store(race_root)
        records = [rev for rev in revocations if final.record_path(f'revocation:{rev.revocation_id}').exists()]
        events = [rev for rev in revocations if final._authority_event_path('revocation', rev.revocation_id).exists()]
        status = final.get_revocation_status(decision2.decision_id)
        result['cross_process_race'] = {
            'outcomes': sorted(outcomes), 'successes': sum(item[0] == 'success' for item in outcomes),
            'identity_conflict_refusals': sum(item == ('refusal', 'IDENTITY_PAYLOAD_CONFLICT') for item in outcomes),
            'revocation_records': len(records), 'authority_events': len(events),
            'fresh_store_status': status, 'hang': False,
        }
        assert result['cross_process_race']['successes'] == result['cross_process_race']['identity_conflict_refusals'] == 1
        assert len(records) == len(events) == 1 and status == 'REVOKED'
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
