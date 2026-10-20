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
