import hashlib, json, re

PREFIX=b"vip-siglip-three-way/v1\x00"
DEC=re.compile(r"^-?[0-9]+\.[0-9]{6}$")
DOMAINS={"corpus-manifest","sample-plan","artifact:sample-plan","query-set","judgment-set","join:judgment",
         "identity:sample-table","manifest:frame-extraction","policy:sampling","policy:selected-stream",
         "protocol:execution","protocol:relevance","protocol:metrics","protocol:performance",
         "rules:winner","schema:result","manifest:run","receipt:freeze","receipt:runtime",
         "receipt:envelope","output:metrics","output:performance"}

class C14nError(ValueError): pass

def _enc(v, depth=0):
    if depth>64: raise C14nError("DEPTH_EXCEEDED")
    if v is None: return "null"
    if v is True: return "true"
    if v is False: return "false"
    if isinstance(v,int):
        # reject bool already handled; arbitrary ints allowed as JSON ints
        return str(v)
    if isinstance(v,float): raise C14nError("FLOAT_FORBIDDEN_IN_DIGEST_INPUT")
    if isinstance(v,str):
        if DEC.match(v): return json.dumps(v, ensure_ascii=False)  # decimal-as-string is just a string
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v,list): return "["+",".join(_enc(x,depth+1) for x in v)+"]"
    if isinstance(v,dict):
        for k in v:
            if not isinstance(k,str): raise C14nError("NON_STRING_KEY")
        return "{"+",".join(json.dumps(k,ensure_ascii=False)+":"+_enc(v[k],depth+1)
                            for k in sorted(v))+"}"
    raise C14nError("UNSUPPORTED_TYPE")

def canonical_payload(obj): return _enc(obj).encode("utf-8")

def digest(domain,obj):
    if domain not in DOMAINS: raise C14nError("UNKNOWN_DOMAIN:"+str(domain))
    return hashlib.sha256(PREFIX+domain.encode()+b"\x00"+canonical_payload(obj)).hexdigest()

def md_projection(text):
    t=text.replace("\r\n","\n").replace("\r","\n")
    t="\n".join(line.rstrip(" \t") for line in t.split("\n"))
    return (t.rstrip("\n")+"\n").encode("utf-8")

def csv_projection(rows, header_order):
    # rows: list[dict]; freeze header order; blank->null; sort by frozen key
    key=header_order[0]
    out=[]
    for r in rows:
        out.append([None if str(r[h])=="" else str(r[h]) for h in header_order])
    out.sort(key=lambda rr: tuple("" if x is None else x for x in rr))
    return out

# --- selftests ---
a={"b":1,"a":[3,2,1],"c":{"y":"é","x":None},"d":"0.123456"}
b={"d":"0.123456","c":{"x":None,"y":"é"},"a":[3,2,1],"b":1}
assert canonical_payload(a)==canonical_payload(b)
assert digest("corpus-manifest",a)==digest("corpus-manifest",b)
assert digest("query-set",a)!=digest("judgment-set",a)
for bad in [1.5, {"x":1.0}]:
    try: canonical_payload(bad); raise SystemExit("FAIL float accepted")
    except C14nError: pass
try: digest("nope",{}); raise SystemExit("FAIL unknown domain accepted")
except C14nError: pass
try: canonical_payload({1:"x"}); raise SystemExit("FAIL nonstring key accepted")
except C14nError: pass
assert DEC.match("0.123456") and DEC.match("-1.500000")
assert not DEC.match("1e-6") and not DEC.match("0.1")
md=b"# T\r\nline  \t\r\n\r\n"
assert md_projection(md.decode())==b"# T\nline\n"
rows=[{"id":"2","v":"x"},{"id":"1","v":""}]
assert csv_projection(rows,["id","v"])==[["1",None],["2","x"]]
print("c14n sample payload:",canonical_payload(a).decode())
print("digest(corpus-manifest):",digest("corpus-manifest",a))
print("ALL vip-c14n-v1 SELFTESTS PASS")
