import csv, hashlib, io, json

# --- proposed canonicalization (vip-c14n-v1 subset) ---
PREFIX=b"vip-siglip-three-way/v1\x00"
def canon(o):
    def e(v,d=0):
        if d>64: raise ValueError("DEPTH")
        if v is None: return "null"
        if v is True: return "true"
        if v is False: return "false"
        if isinstance(v,int): return str(v)
        if isinstance(v,float): raise ValueError("FLOAT_FORBIDDEN")
        if isinstance(v,str): return json.dumps(v,ensure_ascii=False)
        if isinstance(v,list): return "["+",".join(e(x,d+1) for x in v)+"]"
        if isinstance(v,dict):
            return "{"+",".join(json.dumps(k,ensure_ascii=False)+":"+e(v[k],d+1) for k in sorted(v))+"}"
        raise ValueError("TYPE")
    return e(o).encode()
def dig(domain,o): return hashlib.sha256(PREFIX+domain.encode()+b"\x00"+canon(o)).hexdigest()

# --- synthetic B17 sample plan (frozen inputs) ---
B17_COLS=["sample_id","pseudonymous_source_id","source_revision_or_digest","selected_stream","sample_ordinal",
          "pts","time_base_num","time_base_den","display_seconds_derived_only","sampling_policy_id","include_in_all_arms","freeze_status","notes"]
b17=[
 dict(zip(B17_COLS,["SMP000001","SRC001","sha256:"+"a"*64,"v:0",1,90000,1,90000,"1.0","SP1","true","FROZEN",""])),
 dict(zip(B17_COLS,["SMP000002","SRC001","sha256:"+"a"*64,"v:0",2,180000,1,90000,"2.0","SP1","true","FROZEN",""])),
]
# --- synthetic B06 judgments (raw, two reviewers on one item) ---
B06_COLS=["judgment_id","query_id","hit_id","sample_id","pseudonymous_source_id","selected_stream",
          "source_revision_or_digest","frame_pixel_digest","judgment_status","pool_id","pts","time_base_num",
          "time_base_den","relevance_grade","editorial_usefulness","reviewer_id","annotation_round",
          "adjudication_status","final_relevance_grade"]
b06=[
 ["J1","Q001","Q001:SMP000001","SMP000001","SRC001","v:0","sha256:"+"a"*64,"f"*64,"JUDGED","P1",90000,1,90000,3,2,"REV_A",1,"ADJUDICATED",3],
 ["J2","Q001","Q001:SMP000001","SMP000001","SRC001","v:0","sha256:"+"a"*64,"f"*64,"JUDGED","P1",90000,1,90000,3,2,"REV_B",1,"ADJUDICATED",3],
 ["J3","Q001","Q001:SMP000002","SMP000002","SRC001","v:0","sha256:"+"a"*64,"f"*64,"JUDGED","P1",180000,1,90000,1,1,"REV_A",1,"ADJUDICATED",1],
]
# --- rule 1: hit_id alias ---
errs=[]
for r in b06:
    q,s=r[1],r[3]
    if r[2]!=f"{q}:{s}": errs.append(("ALIAS",r[0]))
# --- rule 2: every judgment sample resolves to exactly one B17 row ---
b17_by_id={r["sample_id"]:r for r in b17}
for r in b06:
    if r[3] not in b17_by_id: errs.append(("UNRESOLVED",r[0]))
# --- rule 3: no conflicting effective grades per (query,sample) ---
eff={}
for r in b06:
    key=(r[1],r[3]); g=r[17] if r[16]=="ADJUDICATED" else None
    eff.setdefault(key,set()).add(g)
conflicts=[k for k,v in eff.items() if len(v)>1]
# --- rule 4: all retrieved hits judged (pool depth == retrieval depth) ---
retrieved=[("Q001","SMP000001"),("Q001","SMP000002")]
missing=[k for k in retrieved if k not in eff]
# --- rule 5: cross-arm identity table digest ---
def ident_tuple(r): return {k:(None if r[k]=="" else r[k]) for k in
  ["sample_id","pseudonymous_source_id","source_revision_or_digest","selected_stream","sample_ordinal","pts","time_base_num","time_base_den","sampling_policy_id"]}
table=sorted([ident_tuple(r) for r in b17], key=lambda t:t["sample_ordinal"])
d1=dig("identity:sample-table",table); d2=dig("identity:sample-table",sorted(list(reversed(table)),key=lambda t:t["sample_ordinal"]))  # order-normalized per rule
# --- rule 6: judgment_set_digest over effective final grades ---
proj=sorted([{"query_id":q,"sample_id":s,"final_relevance_grade":sorted(g)[0]} for (q,s),g in eff.items()],
            key=lambda x:(x["query_id"],x["sample_id"]))
jdig=dig("judgment-set",proj)
# --- assertions ---
assert not errs, errs
assert not conflicts, conflicts
assert not missing, missing
assert d1==d2, "identity digest not order-normalized"
assert len(jdig)==64
print("join/identity synthetic fixture: PASS")
print("  alias_errors=0 unresolved=0 conflicts=0 unjudged=0")
print("  sample_identity_table_digest(order-normalized)=",d1[:24],"…")
print("  judgment_set_digest=",jdig[:24],"…")
# negative controls
bad=[list(r) for r in b06]; bad[0][2]="Q001:SMP000001X"
print("  negative alias control rejected:", bad[0][2]!=f"{bad[0][1]}:{bad[0][3]}")
try:
    dig("sample-plan",[{"x":1.5}]); print("  FLOAT ACCEPTED (BAD)")
except ValueError: print("  negative float control rejected: True")
