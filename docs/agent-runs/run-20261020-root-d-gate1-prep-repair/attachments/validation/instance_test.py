import json, re
from jsonschema import Draft202012Validator

d=json.load(open('docs/benchmarks/siglip-three-way/B10_result-schema.json'))
defs=d.get('$defs',{})

def fill(schema, name=None):
    if '$ref' in schema: return fill(defs[schema['$ref'].split('/')[-1]], name)
    if 'const' in schema: return schema['const']
    if 'enum' in schema: return schema['enum'][0]
    t=schema.get('type'); types=t if isinstance(t,list) else [t]
    if 'object' in types:
        out={}
        for r in schema.get('required',[]): out[r]=fill(schema.get('properties',{}).get(r,{}),r)
        return out
    if 'array' in types:
        it=schema.get('items',{})
        n=schema.get('minItems',0)
        if name=='hits' and n==0: n=1
        return [fill(it) for _ in range(n)]
    if 'integer' in types: return schema.get('minimum',0)
    if 'number' in types: return schema.get('minimum',0)
    if 'boolean' in types: return True
    if 'string' in types:
        pat=schema.get('pattern','')
        m=re.search(r'\{(\d+)\}',pat)
        if 'hex' in pat or '[0-9a-f]' in pat:
            return 'a'*int(m.group(1)) if m else 'a'*64
        if 'SMP' in pat: return 'SMP000001'
        if ':' in pat: return 'Q001:SMP000001'
        return 'x' if schema.get('minLength',0)>0 else ''
    return 'x'

inst={}
for r in d['required']: inst[r]=fill(d['properties'][r],r)
inst['candidate']='VIP_V2_BASE'; inst['embedding_dimension']=768
V=Draft202012Validator(d)
errs=[e.message for e in V.iter_errors(inst)]
print("positive v3 instance valid:", not errs, errs[:3])
def bad(mut):
    x=json.loads(json.dumps(inst)); mut(x); return len(list(V.iter_errors(x)))>0
print("negative wrong dim voided:", bad(lambda x:x.update(embedding_dimension=1152)))
print("negative missing sample_id voided:", bad(lambda x:x['query_results'][0]['hits'][0].pop('sample_id')))
print("negative bad hit_id alias voided:", bad(lambda x:x['query_results'][0]['hits'][0].update(hit_id='NOPE')))
print("operational null accepted:", bad(lambda x:x['operational_summary'].update({'warm_query_ms_p90':None,'unmeasured_fields':['warm_query_ms_p90']})) is False)
print("schema_version=2 rejected:", bad(lambda x:x.update(schema_version=2)))
print("missing digest_algorithm rejected:", bad(lambda x:x.pop('digest_algorithm')))
print("undocumented float in identity field rejected:", bad(lambda x:x.update(sample_identity_table_digest=1.5)))

# --- B11 frozen-manifest estimand_plan contract (G1-DOCS-CONTRACT-CLOSE) ---
# RED->GREEN: the documented default estimand_plan=THREE_ARM_FULL (B13:28/B12:38/B16:134,
# BQ-05) must be accepted by a FROZEN manifest. ITT_FROZEN_DENOM/COMPLETE_CASE are the
# B07 primary/secondary estimand identities (denominator policy), not comparison-scope values.
import subprocess, sys
PREDECESSOR = "338973ff3fd711c1d137c6003d748fb8a1468dc1"
B11 = "docs/benchmarks/siglip-three-way/B11_run-manifest.schema.json"
B11_TPL = "docs/benchmarks/siglip-three-way/B11_benchmark-run-manifest-template.yaml"

def _res(s, defs):
    while '$ref' in s:
        s = defs[s['$ref'].split('/')[-1]]
    return s

def _fill(s, defs, key=None):
    s = _res(s, defs)
    if 'const' in s: return s['const']
    if 'enum' in s: return s['enum'][0]
    if 'anyOf' in s:
        brs = [_res(b, defs) for b in s['anyOf']]
        for b in brs:
            if 'const' in b: return b['const']
        for b in brs:
            if b.get('pattern') and '[0-9a-f]{64}' in b['pattern']: return 'a'*64
        for b in brs:
            if b.get('type') != 'null': return _fill(b, defs, key)
    if 'oneOf' in s:
        brs = [_res(b, defs) for b in s['oneOf']]
        for b in brs:
            if 'const' in b: return b['const']
        return _fill(brs[0], defs, key)
    t = s.get('type'); types = t if isinstance(t, list) else [t]
    if 'object' in types:
        props = s.get('properties', {})
        return {r: _fill(props.get(r, {}), defs, r) for r in s.get('required', [])}
    if 'array' in types:
        n = s.get('minItems', 0)
        if key in ('tokenizer_dependencies', 'latency_probe_query_ids', 'cold_query_ids',
                   'owner_decision_pending_fields', 'provisional_design_fields') and n == 0:
            n = 1
        return [_fill(s.get('items', {}), defs) for _ in range(n)]
    if 'integer' in types: return s.get('minimum', 1)
    if 'number' in types: return s.get('minimum', 0)
    if 'boolean' in types: return True
    if 'string' in types:
        pat = s.get('pattern', ''); m = re.search(r'\{(\d+)\}', pat)
        if '[0-9a-f]' in pat and m: return 'a'*int(m.group(1))
        if 'date-time' in str(s.get('format', '')) or 'T' in pat: return '2026-10-21T00:00:00Z'
        return 'x'*max(s.get('minLength', 0), 1)
    return None

def _frozen(schema, estimand_plan):
    inst = _fill(schema, schema.get('$defs', {}))
    inst['template_state'] = 'FROZEN'
    inst['execution_authorized'] = False
    inst['benchmark']['estimand_plan'] = estimand_plan
    return inst

def _enum_locations(node, key):
    out = []
    if isinstance(node, dict):
        if key in node and isinstance(node[key], dict):
            branches = [node[key]] + node[key].get('anyOf', [])
            for b in branches:
                if isinstance(b, dict) and 'enum' in b:
                    out.append(list(b['enum']))
        for v in node.values(): out.extend(_enum_locations(v, key))
    elif isinstance(node, list):
        for v in node: out.extend(_enum_locations(v, key))
    return out

pred = json.loads(subprocess.run(["git", "show", f"{PREDECESSOR}:{B11}"],
                                 capture_output=True, text=True, check=True).stdout)
new = json.load(open(B11))
inst = _frozen(new, "THREE_ARM_FULL")
pv, nv = Draft202012Validator(pred), Draft202012Validator(new)
perr = sorted((list(e.path), e.message) for e in pv.iter_errors(inst))
nerr = sorted((list(e.path), e.message) for e in nv.iter_errors(inst))
red = any(p == ['benchmark', 'estimand_plan'] for p, _ in perr)
print("B11 RED predecessor rejects documented default THREE_ARM_FULL:", red)
print("B11 GREEN current schema accepts frozen THREE_ARM_FULL manifest:", not nerr, [m for _, m in nerr][:3])
enums = _enum_locations(new, 'estimand_plan')
want = sorted(["THREE_ARM_FULL", "REDUCED_TWO_ARM"])
print("B11 estimand_plan enum locations:", len(enums), enums,
      "| scope-only and consistent:", len(enums) == 2 and all(sorted(e) == want for e in enums))
tpl_line = next(l for l in open(B11_TPL) if l.strip().startswith('estimand_plan:'))
tpl_placeholder = tpl_line.split('"')[1]
tpl_vals = sorted(tpl_placeholder.strip('<>').split('_OR_'))
print("B11 template placeholder agrees with enum:", tpl_vals == want, tpl_vals)
bad_scope = _frozen(new, "BOGUS_SCOPE")
print("B11 negative undocumented scope still rejected:", bool(list(nv.iter_errors(bad_scope))))
tpl_state = _frozen(new, tpl_placeholder)
tpl_state['template_state'] = 'TEMPLATE'
print("B11 TEMPLATE-state manifest accepts placeholder estimand:", not list(nv.iter_errors(tpl_state)))
if not (red and not nerr and len(enums) == 2 and all(sorted(e) == want for e in enums)
        and tpl_vals == want and bool(list(nv.iter_errors(bad_scope)))):
    print("FAIL B11 estimand_plan contract", file=sys.stderr)
    sys.exit(1)
