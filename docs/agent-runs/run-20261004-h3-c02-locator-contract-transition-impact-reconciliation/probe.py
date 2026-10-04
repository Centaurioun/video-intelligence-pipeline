"""Read-only design probe: intercept JSON loads in memory, never edit shared state."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / 'scripts'), str(root / 'src')]
spec = importlib.util.spec_from_file_location('atlas_verifier', root / 'scripts/verify-remaining-work-atlas.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
a_path = root / '.orchestration/remaining-work/atlas/atlas.json'
p_path = root / '.orchestration/remaining-work/atlas/contract-registry.json'
a = json.loads(a_path.read_text())
p = json.loads(p_path.read_text())
original_load = v.load_json
new = '5d1baccec2576cce0a79b3fe3d94eda22f2dc4b6'
scoped = '8dcbaaff709457652c9bc46ccf627f3854ae4f66'
results = {}

def run(name, atlas, provenance, core_override=None):
    def load(path, problems, label):
        if path == a_path:
            return copy.deepcopy(atlas)
        if path == p_path:
            return copy.deepcopy(provenance)
        value = original_load(path, problems, label)
        if core_override and path == core_override[0]:
            value = copy.deepcopy(value)
            pins = value['prompt_core']['consumed_contracts']
            existing = next((c for c in pins if c['id'] == 'canonical_contracts'), None)
            if existing:
                existing['fingerprint'] = new
            else:
                pins.append({'id':'canonical_contracts', 'fingerprint':new})
        return value
    v.load_json = load
    errors = v.Problems()
    _, nodes = v.verify_atlas(root, a_path, errors)
    v.verify_prompt_metadata(root, nodes, errors)
    results[name] = errors.items
    v.load_json = original_load

run('baseline', a, p)
x = copy.deepcopy(a)
y = copy.deepcopy(p)
x['contract_registry']['canonical_contracts'] = new
for e in y['entries']:
    if e['id'] == 'canonical_contracts':
        e['fingerprint'] = new
run('A_global_registry_only', x, y)
x = copy.deepcopy(a)
y = copy.deepcopy(p)
x['contract_registry']['locator_source_observation_semantics_v1'] = scoped
y['entries'].append({'id':'locator_source_observation_semantics_v1','fingerprint':scoped,'kind':'GIT_BLOB','source':'PROPOSED_SOURCE_NOT_AUTHORITY'})
run('B_additive_registry_only', x, y)
n = next(n for n in a['nodes'] if n['id'] == 'H3-C05')
core = (root / n['prompt_core_ref']).with_name('core.json')
run('D_core_only_new_canonical', a, p, (core, new))
x = copy.deepcopy(a)
for c in next(n for n in x['nodes'] if n['id']=='H3-C05')['consumed_contracts']:
    if c['id']=='canonical_contracts': c['fingerprint']=new
run('D_core_and_node_new_canonical', x, p, (core, new))
assert not results['baseline']
assert len(results['A_global_registry_only']) == 22
assert not results['B_additive_registry_only']
assert results['D_core_only_new_canonical'] == ['prompt consumed_contracts mismatch for H3-C05']
assert results['D_core_and_node_new_canonical'] == ['contract fingerprint mismatch for H3-C05: canonical_contracts']
for task in ['H3-C02', 'H3-C03', 'H3-C04']:
    node = next(n for n in a['nodes'] if n['id']==task)
    core_path = (root / node['prompt_core_ref']).with_name('core.json')
    run('D_core_only_' + task, a, p, (core_path, new))
    assert 'prompt consumed_contracts mismatch for ' + task in results['D_core_only_' + task]
    updated = copy.deepcopy(a)
    row = next(n for n in updated['nodes'] if n['id']==task)
    row['consumed_contracts'].append({'id':'canonical_contracts', 'fingerprint':new})
    run('D_core_and_node_' + task, updated, p, (core_path, new))
    if task == 'H3-C03':
        assert not results['D_core_and_node_' + task]  # dirty exemption only
        row['state'] = 'READY'
        run('D_core_and_node_C03_READY', updated, p, (core_path, new))
        assert 'contract fingerprint mismatch for H3-C03: canonical_contracts' in results['D_core_and_node_C03_READY']
    else:
        assert 'contract fingerprint mismatch for ' + task + ': canonical_contracts' in results['D_core_and_node_' + task]
print(json.dumps(results, indent=2))
