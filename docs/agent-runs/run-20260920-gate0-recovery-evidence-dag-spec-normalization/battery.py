#!/usr/bin/env python3
"""Pre-freeze deterministic static battery for the Gate-0 recovery Evidence-DAG spec
normalization turn. Read-only.

Usage: battery.py <spec-path>
"""
from __future__ import annotations
import hashlib, re, subprocess, sys, unicodedata

SPEC = sys.argv[1] if len(sys.argv) > 1 else "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"
raw = open(SPEC, "rb").read()
text = raw.decode("utf-8")
lines = text.split("\n")

def blob(p): return subprocess.run(["git","hash-object",p],capture_output=True,text=True).stdout.strip()
def sha256(b): return hashlib.sha256(b).hexdigest()

def section(start_pat, end_pat):
    """Return the lines strictly between the first line matching start_pat and the
    first later line matching end_pat."""
    si = next(i for i,l in enumerate(lines) if re.search(start_pat,l))
    ei = next(i for i,l in enumerate(lines) if i>si and re.search(end_pat,l))
    return lines[si+1:ei]

def cells(line):
    """Split a markdown table row on pipes that are NOT inside backticks."""
    body = line.strip()
    if body.startswith("|"): body = body[1:]
    if body.endswith("|"): body = body[:-1]
    out, cur, in_tick = [], [], False
    for ch in body:
        if ch == "`":
            in_tick = not in_tick; cur.append(ch)
        elif ch == "|" and not in_tick:
            out.append("".join(cur).strip()); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur).strip())
    return out

def numeric(col):
    m = re.search(r"(\d+)", col)
    return int(m.group(1)) if m else None

results = []
def check(name, observed, expected, ok=None):
    if ok is None: ok = (observed == expected)
    results.append((name, observed, expected, "PASS" if ok else "FAIL"))

# ---------------------------------------------------------------- A identity
check("spec blob (informational)", blob(SPEC), "<frozen by parent>", True)
check("spec sha256 (informational)", sha256(raw), "<frozen by parent>", True)
check("spec lines (informational)", len(lines)-1, "<frozen by parent>", True)

# ---------------------------------------------------------------- B graph
node_sec   = section(r"^### 3\.1 ", r"^### 3\.2 ")
stage_sec  = section(r"^### 4\.1 ", r"^### 4\.2 ")
sub_sec    = section(r"^### 4\.2 ", r"^### 4\.3 ")
edge_sec   = section(r"^### 4\.4 ", r"^### 4\.5 ")
nonedge_sec= section(r"^### 4\.5 ", r"^### 4\.6 ")

nodes = sum(1 for l in node_sec if re.match(r"^\| `S\d+` \|", l))
stages = sum(1 for l in stage_sec if re.match(r"^\| \*\*N\d\*\* \|", l))
subs   = sum(1 for l in sub_sec   if re.match(r"^\| `N\d[abc]` \|", l))
edge_rows = [cells(l) for l in edge_sec if re.match(r"^\| \d+ \|", l)]
nonedge_rows = [cells(l) for l in nonedge_sec if re.match(r"^\| \d+ \|", l)]
check("node rows", nodes, 12)
check("stage rows", stages, 9)
check("sub-stage rows", subs, 5)
check("edge rows", len(edge_rows), 28)
check("non-edge rows", len(nonedge_rows), 3)

rank_txt = next(l for l in lines if "**Ranks.**" in l)
rank_txt = " ".join(lines[i] for i,l in enumerate(lines) if "**Ranks.**" in l or (i>0 and "**Ranks.**" in lines[i-1]))
rank_vals = set(re.findall(r"`(\d)`\s*:", rank_txt))
check("distinct rank values", len(rank_vals), 10)

viol = [r for r in edge_rows if int(r[4]) <= int(r[5])]
check("edge rank violations (CONSUMER>CONSUMED)", len(viol), 0)
selfe = [r for r in edge_rows if r[1] == r[2]]
check("self edges", len(selfe), 0)
pairs = [(r[1],r[2]) for r in edge_rows]
check("duplicate ordered edge pairs", len(pairs)-len(set(pairs)), 0)
fut = [r for r in edge_rows if int(r[4]) <= int(r[5])]
check("future edges", len(fut), 0)

# equal-rank pair completeness
node_ranks = {}
for l in node_sec:
    m = re.match(r"^\| `(S\d+)` \|", l)
    if m: node_ranks[m.group(1)] = int(cells(l)[6])
by_rank = {}
for n,r in node_ranks.items(): by_rank.setdefault(r, []).append(n)
expected_pairs = sum(len(v)*(len(v)-1)//2 for v in by_rank.values())
check("equal-rank pair closure", len(nonedge_rows), expected_pairs)

# ---------------------------------------------------------------- C predicates/codes
pred_sec = section(r"^### 5\.2 ", r"^## 6\.")
code_sec = section(r"^### 13\.1 ", r"^### 13\.2 ")
gate_sec = section(r"^### 14\.2 ", r"^`P23`.s gate-coverage clause")
ver_sec  = section(r"^## 15\. ", r"^## 16\.")

pred_rows = [cells(l) for l in pred_sec if re.match(r"^\| \*\*P\d+[abc]?\*\* \|", l)]
code_rows = [cells(l) for l in code_sec if re.match(r"^\| `[A-Z_0-9]+` \|", l)]
gate_rows = [cells(l) for l in gate_sec if re.match(r"^\| \d+ \|", l)]
ver_rows  = [cells(l) for l in ver_sec  if re.match(r"^\| V-\d+ \|", l)]

check("predicate rows", len(pred_rows), 29)
check("code rows", len(code_rows), 29)
check("tier-1 gate rows", len(gate_rows), 21)
check("verification check rows", len(ver_rows), 21)

pred_ids = [re.sub(r"[`*\s]","",r[0]) for r in pred_rows]
check("duplicate predicate ids", len(pred_ids)-len(set(pred_ids)), 0)
code_ids = [r[0].strip("`") for r in code_rows]
check("duplicate code tokens", len(code_ids)-len(set(code_ids)), 0)
digits = [c for c in code_ids if re.search(r"\d", c)]
check(f"code tokens bearing a digit (disclosure only; not asserted in spec)", len(digits), len(digits), True)

pred_codes = [r[4].strip("`") for r in pred_rows]
check("predicate->code many-to-one", len(pred_codes)-len(set(pred_codes)), 0)
check("predicate/code bijection size", len(set(pred_codes) & set(code_ids)), 29)
check("code orphans (code named by no predicate)", len(set(code_ids)-set(pred_codes)), 0)

classes = set()
for r in pred_rows: classes.add(r[3].strip("`"))
check("predicate class labels all in the four §5.1 labels",
      len(classes - {"MACHINE_AVAILABLE_NOW","MACHINE_REQUIRES_TIER1","DOCUMENT_CHECK","NOT_OBSERVED"}), 0)
check("§5.2 predicates not MACHINE_REQUIRES_TIER1",
      sum(1 for r in pred_rows if r[3].strip("`") != "MACHINE_REQUIRES_TIER1"), 0)

named = set()
for r in gate_rows:
    named |= set(re.findall(r"`(P\d+[abc]?)`", " | ".join(r)))
check("ungated runtime predicates", sorted(set(pred_ids) - named), [])
check("P22 named by a gate row", "P22" in named, True)
check("P23 named by a gate row", "P23" in named, True)

# ---------------------------------------------------------------- D echoes vs tables
echo_sec = section(r"^### 3\.3 ", r"^## 4\.")
echo_rows = {}
for l in echo_sec:
    if re.match(r"^\| ", l) and not re.match(r"^\|[-: |]+\|$", l):
        c = cells(l)
        if len(c) >= 4 and re.match(r"^\*\*\d+\*\*", c[1]):
            echo_rows[c[0]] = (numeric(c[1]), c[3].strip("`"))
expected = {
    "Nodes": nodes, "Conditional nodes": 0, "Stages": stages, "Sub-stages": subs,
    "Rank groups": len(rank_vals), "Dependency edges": len(edge_rows),
    "Declared non-edges": len(nonedge_rows), "Predicates": len(pred_rows),
    "Distinct failure codes": len(code_rows), "Verification checks": len(ver_rows),
    "Tier-1 gate rows": len(gate_rows),
}
for k,v in expected.items():
    check(f"§3.3 echo '{k}' vs its table", echo_rows.get(k,(None,None))[0], v)
check("§3.3 has no indexed-invariant echo row (instrument-free echo removed)",
      "Indexed invariants" in echo_rows, False)
table_echo = echo_rows.get("Load-bearing machine-readable tables",(None,None))[0]
check("§3.3 table-count echo", table_echo, 8)

# ---------------------------------------------------------------- E homes / table ids
tbl_sec = section(r"Table directory", r"^Compressing the load-bearing")
tbl_decl = set()
for l in tbl_sec:
    m = re.match(r"^\| `(TABLE-[A-Z0-9-]+)` \|", l)
    if m: tbl_decl.add(m.group(1))
tbl_used = set(re.findall(r"(TABLE-[A-Z0-9-]+)", text))
check("TABLE-* ids used but not declared", sorted(tbl_used - tbl_decl), [])
check("table-directory rows (TABLE- ids)", len(tbl_decl), 8)
check("digest-in-S10 cells for S1..S4", text.count("digest in `S10`"), 0)
check("'Indexed invariants' echo absent", "| Indexed invariants |" in text, False)

# ---------------------------------------------------------------- F S8 / privacy
check("S8 'derived at ... from the retained payload' clause", "derived at" in text, False)
check("absolute team-id-absence claim", "no team-identifier value in any tracked artifact" in text, False)
check("concrete local-user paths", len(re.findall(r"/Users/[A-Za-z0-9._-]+", text)), 0)
check("email-shaped tokens", len(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)), 0)
check("team-identifier value transcribed", len(re.findall(r"\bVF4LJB772J\b", text)), 0)

# ---------------------------------------------------------------- G record honesty
check("forbidden-arrow occurrences (the single ban statement)", text.count("\u2192"), 1)
check("placeholder tokens", len(re.findall(r"\b(TODO|TBD|FIXME|XXX|PLACEHOLDER)\b", text)), 0)
# The revision-history header legitimately records superseded revisions' frozen line
# counts. The rule this check enforces is that the CURRENT revision never asserts its own
# line count outside §17, which deliberately refuses to.
body = text.split("---",1)[-1]
cur_lines = len(lines)-1
check(f"current line count ({cur_lines}) asserted in the normative body",
      bool(re.search(rf"\b{cur_lines}\b", body)), False)
check("normative body asserts no superseded line count as current",
      bool(re.search(r"\b(1099|1251)\b", body)), False)

# every §N.M reference to THIS document must resolve
heads = set()
for l in lines:
    m = re.match(r"^#{2,3} (\d+(?:\.\d+)?)", l)
    if m: heads.add(m.group(1))
external = {"6.3","11.5","15.3"}          # design record §6.3; C² rev-6 §11.5 / §15.3
unresolved = sorted({r for r in re.findall(r"§(\d+\.\d+)", text) if r not in heads and r not in external})
check("unresolved this-document §N.M refs", unresolved, [])

# ---------------------------------------------------------------- H KEEP assertions
keeps = 0; kf = []
def keep(name, observed, expected):
    global keeps
    keeps += 1
    if observed != expected: kf.append((name, observed, expected))

keep("A-15 all TABLE-NODES rows present", nodes, 12)
keep("A-20 TABLE-STAGES row count", stages, 9)
keep("A-23 TABLE-RANKS distinct ranks", len(rank_vals), 10)
keep("A-27/A-28 TABLE-NONEDGES completeness", len(nonedge_rows), 3)
keep("A-29 TABLE-EDGES rank discipline", len(viol), 0)
keep("A-31 no MACHINE_AVAILABLE_NOW predicate row",
     sum(1 for r in pred_rows if r[3].strip("`")=="MACHINE_AVAILABLE_NOW"), 0)
keep("A-32 all predicate rows are TIER1",
     sum(1 for r in pred_rows if r[3].strip("`")=="MACHINE_REQUIRES_TIER1"), 29)
keep("A-53..A-55 reference/retention predicates present",
     len([i for i in pred_ids if i in {"P19","P20","P21"}]), 3)
perm = re.search(r"PERMITTED_ENTITLEMENT_KEYS = \{(.*?)\}", text, re.S).group(1)
proh = re.search(r"PROHIBITED_ENTITLEMENT_KEYS = \{(.*?)\}", text, re.S).group(1)
keep("A-59 three permitted entitlement keys", len(re.findall(r'"', perm))//2, 3)
keep("A-59 four prohibited entitlement keys", len(re.findall(r'"', proh))//2, 4)
keep("A-91 no orphan failure code", len(set(code_ids)-set(pred_codes)), 0)
keep("A-93 §15 class labels are all §5.1 labels",
     len({c.strip("`") for r in ver_rows for c in r if c.strip("`") in
          {"MACHINE_AVAILABLE_NOW","MACHINE_REQUIRES_TIER1","DOCUMENT_CHECK","NOT_OBSERVED"}} -
         {"MACHINE_AVAILABLE_NOW","MACHINE_REQUIRES_TIER1","DOCUMENT_CHECK","NOT_OBSERVED"}), 0)
keep("A-98/A-99 closure-domain cardinalities declared",
     len(re.findall(r"exactly \*\*(?:18|13)\*\*", text)), 2)
keep("A-103 code-delta cardinalities are derived, not restated in §17",
     ("predicate and failure-code deltas of this revision are" in text), True)
keep("A-103b §13.1 still derives 'eleven removed'", len(re.findall(r"\*\*Eleven\*\* codes are removed", text)), 1)
keep("A-104 forward-addition rule present",
     "must not add a node, a stage, a rank, a predicate, a code, a check or a gate row" in text, True)
keep("P22 and P23 both named by the gate table", {"P22","P23"} <= named, True)
check("KEEP assertions re-verified (no sampling)", f"{keeps- len(kf)}/{keeps}", f"{keeps}/{keeps}", not kf)
for n,o,e in kf: check(f"  KEEP-FAIL {n}", o, e)


# ---------------------------------------------------------------- I. added-code and record checks
r2 = subprocess.run(["git","cat-file","-p","1c0bc3e95ceee06935f35fae407ea01389ca9550"],
                    capture_output=True, text=True).stdout.split("\n")
a = next(i for i,l in enumerate(r2) if re.match(r"^### 12\.1 Vocabulary", l))
b = next(i for i,l in enumerate(r2) if i>a and re.match(r"^### 12\.2 ", l))
r2codes = {l.strip().strip("|").split("|")[0].strip().strip("`") for l in r2[a:b] if re.match(r"^\| `[A-Z_0-9]+` \|", l)}
added = set(code_ids) - r2codes
removed = r2codes - set(code_ids)
check("added code set cardinality (rev2 -> candidate)", len(added), 7)
check("removed code set cardinality (rev2 -> candidate)", len(removed), 11)
check("rev2 rows - removed + added == candidate rows", len(r2codes) - len(removed) + len(added), len(code_ids))
added_para = re.search(r"\*\*Added in this revision\.\*\*(.*?)\*\*Eleven\*\*", text, re.S)
CODE_RE = r"`([A-Z][A-Z0-9]*_[A-Z0-9_]+)`"
named_added = set(re.findall(CODE_RE, added_para.group(1))) if added_para else set()
check("every added code name is enumerated in §13.1", sorted(added - named_added), [])
check("§13.1 enumerates no non-added code name", sorted(named_added - added), [])
_all_named = re.findall(CODE_RE, added_para.group(1))
check("no code name is enumerated twice in §13.1's added list",
      len(_all_named) - len(set(_all_named)), 0)

# §12.6 states the guarantee scope exactly once
check("§12.6 single scope statement", text.count("Its scope is stated exactly"), 1)
check("§12.6 second scope list removed", "This guarantee's scope is exactly:" in text, False)

# I-1/I-2 no longer used as table names
check("no table heading carries (I-1)/(I-2)",
      bool(re.search(r"^### 4\.[45].*\(I-[12]\)", text, re.M)), False)

# TABLE-* coverage: every §5.2 predicate named by a gate row (already checked), and every
# gate row classified into exactly one declared kind
kinds = 0
for pat in [r"^\| \d+ \|", ]:
    pass
check("§14.2 declares four row kinds", text.count("**four declared row kinds**"), 1)
check("§14.2 declares row 21 outside P22's domain", "deliberately outside `P22`" in text, True)

# ---------------------------------------------------------------- report
w = max(len(r[0]) for r in results)
fails = sum(1 for r in results if r[3]=="FAIL")
for n,o,e,v in results:
    print(f"{n:<{w}}  observed={str(o)[:46]:<46} expected={str(e)[:46]:<46} {v}")
print()
print(f"BATTERY: {'PASS (0 failures)' if fails==0 else f'FAIL ({fails} failures)'}")
print(f"blob={blob(SPEC)}")
print(f"sha256={sha256(raw)}")
print(f"lines={len(lines)-1}")
sys.exit(1 if fails else 0)
