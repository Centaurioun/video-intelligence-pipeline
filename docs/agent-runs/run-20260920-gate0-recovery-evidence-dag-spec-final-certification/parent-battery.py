#!/usr/bin/env python3
"""PARENT-INDEPENDENT static verification battery for the Gate-0 recovery
Evidence-DAG final spec certification (subject b305655 / blob dc5c2a33).

Written from scratch by the certification coordinator for this turn. Read-only:
it never writes the spec. Usage: parent-battery.py <spec-path>
"""
from __future__ import annotations
import hashlib, re, subprocess, sys

SPEC = sys.argv[1] if len(sys.argv) > 1 else (
    "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md")

EXPECT_BLOB   = "dc5c2a33dec4766c20cdade384066cb6f838a4ba"
EXPECT_SHA256 = "d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55"
EXPECT_LINES  = 1328

raw = open(SPEC, "rb").read()
text = raw.decode("utf-8")
lines = text.split("\n")


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def blob(p: str) -> str:
    return subprocess.run(["git", "hash-object", p],
                          capture_output=True, text=True).stdout.strip()


def section(start_pat, end_pat, _from=0):
    si = next(i for i, l in enumerate(lines) if i >= _from and re.search(start_pat, l))
    if end_pat is None:
        return lines[si + 1:]
    ei = next(i for i, l in enumerate(lines) if i > si and re.search(end_pat, l))
    return lines[si + 1:ei]


def ut(s):
    """strip markdown backticks/bold so id comparisons are literal."""
    return s.replace("`", "").replace("*", "").strip()


def cells(line: str):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    out, cur, tick = [], [], False
    for ch in body:
        if ch == "`":
            tick = not tick
            cur.append(ch)
        elif ch == "|" and not tick:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur).strip())
    return out


SEP = re.compile(r"^\|[\s:\-|]+\|$")


def rows(sec):
    """Data rows of a markdown table, header/separator excluded."""
    out = []
    for l in sec:
        s = l.strip()
        if not s.startswith("|"):
            continue
        if SEP.match(s):
            continue
        out.append(cells(l))
    return out[1:] if out else []   # drop header row


def drow(sec):
    """Rows starting with a numeric first cell (numbered tables)."""
    return [r for r in rows(sec) if r and re.fullmatch(r"\*{0,2}\d+\*{0,2}", r[0])]


results = []


def check(name, observed, expected, ok=None):
    if ok is None:
        ok = (observed == expected)
    results.append((name, observed, expected, "PASS" if ok else "FAIL"))


def note(name, value):
    results.append((name, value, "-", "INFO"))


# ------------------------------------------------------------------ identity
check("SPEC blob", blob(SPEC), EXPECT_BLOB)
check("SPEC sha256", sha256(raw), EXPECT_SHA256)
check("SPEC lines", len(lines) - 1, EXPECT_LINES)
check("SPEC utf-8 strict decode ok", True, True)

# ------------------------------------------------------------------ sections
node_sec    = section(r"^### 3\.1 ", r"^### 3\.2 ")
count_sec   = section(r"^### 3\.3 ", r"^## 4\. ")
stage_sec   = section(r"^### 4\.1 ", r"^### 4\.2 ")
sub_sec     = section(r"^### 4\.2 ", r"^### 4\.3 ")
rank_sec    = section(r"^### 4\.3 ", r"^### 4\.4 ")
edge_sec    = section(r"^### 4\.4 ", r"^### 4\.5 ")
nonedge_sec = section(r"^### 4\.5 ", r"^### 4\.6 ")
pred_sec    = section(r"^### 5\.2 ", r"^## 6\. ")
inv_sec     = section(r"^## 6\. ", r"^## 7\. ")
codes_sec   = section(r"^### 13\.1 ", r"^### 13\.2 ")
gate_sec    = section(r"^### 14\.2 ", r"^### 14\.3 ")
ver_sec     = section(r"^## 15\. ", r"^## 16\. ")
dir_sec     = section(r"^## 17\. ", None)

# ---------------------------------------------------- §3.3 declared echoes
echo = {}
for r in rows(count_sec):
    if len(r) >= 2:
        q = r[0]
        m = re.search(r"\*\*(\d+)\*\*", r[1])
        if m:
            echo[q] = int(m.group(1))
note("§3.3 declared echoes", echo)

nodes    = rows(node_sec)
stages   = rows(stage_sec)
subs     = rows(sub_sec)
edges    = [[ut(c) for c in r] for r in drow(edge_sec)]
nonedges = [[ut(c) for c in r] for r in drow(nonedge_sec)]
preds    = [r for r in rows(pred_sec) if r and re.match(r"^\*\*P\d", r[0])]
codes    = rows(codes_sec)
gate     = drow(gate_sec)
vers     = [r for r in rows(ver_sec) if r and re.fullmatch(r"V-\d+", r[0])]
dirrows  = rows(dir_sec)

check("TABLE-NODES rows", len(nodes), echo.get("Nodes"))
check("conditional nodes declared 0 (§3.2)",
      len(re.findall(r"\*\*This revision declares no conditional node", " ".join(section(r"^### 3\.2 ", r"^### 3\.3 ")))), 1)
check("TABLE-STAGES rows", len(stages), echo.get("Stages"))
check("§4.2 sub-stage rows", len(subs), echo.get("Sub-stages"))
check("TABLE-EDGES rows", len(edges), echo.get("Dependency edges"))
check("TABLE-NONEDGES rows", len(nonedges), echo.get("Declared non-edges"))
check("TABLE-PREDICATES rows", len(preds), echo.get("Predicates"))
check("TABLE-CODES rows", len(codes), echo.get("Distinct failure codes"))
check("TABLE-VERIFICATION-CHECKS rows", len(vers), echo.get("Verification checks"))
check("TABLE-TIER1-GATE rows", len(gate), echo.get("Tier-1 gate rows"))
check("§17 table-directory rows", len(dirrows), echo.get("Load-bearing machine-readable tables"))

# ------------------------------------------------------------ rank model
rankmap = {}
for m in re.finditer(r"\*\*Ranks\.\*\*\s*(.*?)(?:That is the complete rank-group set|$)", " ".join(rank_sec), re.S):
    body = m.group(1)
    for num, ids in re.findall(r"`(\d)`:\s*([^`]*?(?:`[A-Z]\d+`[^`]*?)*?)(?=\s*`\d`:|$)", body):
        found = re.findall(r"`(S\d+)`", ids)
        for n in found:
            rankmap[n] = int(num)
note("rank map from §4.3", rankmap)
check("rank groups (distinct ranks)", len(set(rankmap.values())), echo.get("Rank groups"))
check("rank values contiguous 0..9", sorted(set(rankmap.values())), list(range(10)))

# edges: rank discipline, ranks match map, no dup, no self
bad_order = [r[0] for r in edges
             if not (int(r[4]) > int(r[5]))]
check("edges with CONSUMER_RANK <= CONSUMED_RANK", bad_order, [])
bad_self = [r[0] for r in edges if r[1] == r[2]]
check("edges with CONSUMER == CONSUMED", bad_self, [])
pairs = [(r[1], r[2]) for r in edges]
check("duplicate ordered pairs in TABLE-EDGES", len(pairs) - len(set(pairs)), 0)
rank_mismatch = []
for r in edges:
    for node, col in ((r[1], 4), (r[2], 5)):
        if node in rankmap and rankmap[node] != int(r[col]):
            rank_mismatch.append((r[0], node, rankmap[node], r[col]))
check("edge rank cells disagreeing with §4.3 rank map", rank_mismatch, [])
unknown_rank_nodes = [r[1] for r in edges if r[1] not in rankmap] + \
                     [r[2] for r in edges if r[2] not in rankmap]
check("edge endpoints absent from §4.3 rank map", unknown_rank_nodes, [])

# non-edge completeness
from itertools import combinations
same_rank_pairs = set()
byrank = {}
for n, rk in rankmap.items():
    byrank.setdefault(rk, []).append(n)
for rk, members in byrank.items():
    for a, b in combinations(sorted(members), 2):
        same_rank_pairs.add(frozenset((a, b)))
declared_pairs = set(frozenset((r[1], r[2])) for r in nonedges)
check("enumerated equal-rank pairs", len(same_rank_pairs), len(declared_pairs))
check("equal-rank pairs missing from TABLE-NONEDGES", sorted(map(sorted, same_rank_pairs - declared_pairs)), [])
check("TABLE-NONEDGES rows that are not equal-rank pairs", sorted(map(sorted, declared_pairs - same_rank_pairs)), [])

# ------------------------------------------------- predicate <-> code bijection
code_tokens = set()
for r in codes:
    m = re.match(r"`([A-Z0-9_]+)`$", r[0])
    if m:
        code_tokens.add(m.group(1))
check("distinct code tokens in TABLE-CODES", len(code_tokens), len(codes))

pred_ids, pred_code = [], {}
for r in preds:
    pid = re.sub(r"\*", "", r[0])
    pred_ids.append(pid)
    toks = [t for t in re.findall(r"`([A-Z0-9_]+)`", r[4] if len(r) > 4 else "")]
    pred_code[pid] = toks
check("predicate ids (29 rows: P1-P25 plus a/b/c sub-ids)",
      pred_ids,
      ["P1", "P2", "P3a", "P3b", "P4", "P5a", "P5b", "P6", "P7", "P8", "P9", "P10",
       "P11", "P12", "P13", "P14", "P15", "P16", "P17", "P18a", "P18b", "P18c",
       "P19", "P20", "P21", "P22", "P23", "P24", "P25"])
multi = {p: t for p, t in pred_code.items() if len(t) != 1}
check("predicates naming != 1 code", multi, {})
unknown = {p: t for p, t in pred_code.items() if t and t[0] not in code_tokens}
check("predicates naming a code not in TABLE-CODES", unknown, {})
from collections import Counter
use = Counter(t[0] for t in pred_code.values() if t)
dup_codes = {c: n for c, n in use.items() if n > 1}
check("TABLE-CODES rows named by >1 predicate", dup_codes, {})
orphan_codes = sorted(code_tokens - set(use))
check("TABLE-CODES rows named by no predicate (orphans)", orphan_codes, [])
check("predicate count == code count", len(pred_ids), len(code_tokens))

# ------------------------------------------------------------------ gate model
tier1_preds = [re.sub(r"\*", "", r[0]) for r in preds
               if len(r) > 3 and "MACHINE_REQUIRES_TIER1" in r[3]]
check("predicates classed MACHINE_REQUIRES_TIER1", len(tier1_preds), len(pred_ids))
check("predicates classed MACHINE_AVAILABLE_NOW", 
      [re.sub(r"\*", "", r[0]) for r in preds if len(r) > 3 and "MACHINE_AVAILABLE_NOW" in r[3]], [])

gate_named = {}
for r in gate:
    gate_named[int(re.sub(r"\*", "", r[0]))] = set(re.findall(r"`(P\d+[abc]?)`", " | ".join(r[1:])))
all_named = set().union(*gate_named.values()) if gate_named else set()
check("predicates named by >=1 TIER1 gate row", sorted(set(pred_ids) - all_named), [])
check("P22 named by row 19", "P22" in gate_named.get(19, set()), True)
check("P23 named by row 20", "P23" in gate_named.get(20, set()), True)
check("row 21 names no predicate", gate_named.get(21, set()), set())
check("P22 not in its own capability domain rows 1-18",
      sorted(set().union(*[gate_named.get(i, set()) for i in range(1, 19)]) & {"P22", "P23"}), [])
p23_domain = set(tier1_preds) - {"P23"}
unguarded = sorted(p23_domain - set().union(*[gate_named.get(i, set()) for i in range(1, 20)]))
check("P23 domain predicates unguarded", unguarded, [])
check("P22 domain is exactly rows 1-18 predicate union",
      sorted(set().union(*[gate_named.get(i, set()) for i in range(1, 19)])),
      sorted(set(tier1_preds) - {"P22", "P23"}))
check("gate row count == declared", len(gate), 21)
check("gate rows 1..21 contiguous", sorted(gate_named.keys()), list(range(1, 22)))

# ------------------------------------------------------------------ §15 chips
check("V ids contiguous V-1..V-21", [r[0] for r in vers], ["V-%d" % i for i in range(1, 22)])
count_rows_claim = ["V-1", "V-2", "V-3", "V-4", "V-6", "V-8", "V-11", "V-13", "V-14", "V-15"]
present = set(r[0] for r in vers)
check("§15 declared count-bearing rows exist", [v for v in count_rows_claim if v not in present], [])

# ------------------------------------------------------------------ references
headings = set()
for l in lines:
    m = re.match(r"^#{2,4} (\d+(?:\.\d+)?)\b", l)
    if m:
        headings.add(m.group(1))
refs = set(re.findall(r"§(\d+(?:\.\d+)?)", text))
own_dangling = []
for r in sorted(refs):
    if r in headings or any(h.startswith(r + ".") for h in headings):
        continue
    for m in re.finditer(r"§" + re.escape(r) + r"(?![\d.])", text):
        ctx = text[max(0, m.start() - 46):m.start()]
        external = re.search(r"C²|CANONICAL_CONTRACTS|C[0-9]+\b|rev-[0-9]|design record|"
                             r"record\s*$|ruling\b|authority\b|v1\.0|report\b", ctx)
        own_dangling.append((r, "EXTERNAL" if external else "OWN", " ".join(ctx.split())[-46:]))
check("dangling own-document § references",
      [d for d in own_dangling if d[1] == "OWN"], [])
note("non-own § references (qualifier shown)", [d for d in own_dangling if d[1] == "EXTERNAL"])

table_ids_ref = set(re.findall(r"TABLE-[A-Z0-9-]+", text))
table_ids_dir = set(re.findall(r"`(TABLE-[A-Z0-9-]+)`", " ".join(" ".join(r) for r in dirrows)))
check("TABLE-* referenced but not in §17 directory", sorted(table_ids_ref - table_ids_dir), [])

ipreds = set(re.findall(r"\b(P\d+[abc]?)\b", text))
check("P-ids referenced but not defined in §5.2", sorted(ipreds - set(pred_ids)), [])

defs_I = set(re.findall(r"\b(I-\d+)\b", "\n".join(inv_sec)))
refs_I = set(re.findall(r"\b(I-\d+)\b", text))
check("I-ids referenced but not defined in §6", sorted(refs_I - defs_I), [])
check("I-ids defined in §6", sorted(defs_I, key=lambda s: int(s.split('-')[1])),
      ["I-%d" % i for i in range(1, 13)])

ver_ids = set(r[0] for r in vers)
refs_V = set(re.findall(r"\b(V-\d+)\b", text))
v24_lines = [i + 1 for i, l in enumerate(lines) if "V-24" in l]
check("V-ids referenced but not defined in §15", sorted(refs_V - ver_ids), ["V-24"])
check("V-24 occurs only inside the §1.1 change-log table (lines 45-64)",
      [n for n in v24_lines if not (45 <= n <= 65)], [])

node_ids = set(re.findall(r"`(S\d+)`", " ".join(" ".join(r) for r in nodes)))
refs_S = set(re.findall(r"\b(S\d+)\b", text))
removed_nodes = {"S5", "S6"}
check("S-ids referenced but not defined in §3.1 (excl. declared-removed S5/S6)",
      sorted(refs_S - node_ids - removed_nodes), [])

# code tokens used anywhere outside the vocabulary section
removed_block = ""
mrem = re.search(r"\*\*Removed in this revision\.\*\*(.*?)\*\*Added in this revision", text, re.S)
if mrem:
    removed_block = mrem.group(1)
body_outside = text.replace("\n".join(codes_sec), "").replace(removed_block, "")
used_codes = set(re.findall(r"\b([A-Z][A-Z0-9_]{6,})\b", body_outside))
knownish = set(re.findall(r"\b([A-Z][A-Z0-9_]{6,})\b", text))
check("code-like tokens outside TABLE-CODES that look like failure codes",
      sorted(t for t in used_codes if t.endswith(("_RETAINED", "_MISMATCH", "_UNRESOLVED",
                                                 "_INVALID", "_VIOLATION", "_INCOMPLETE",
                                                 "_UNMET", "_COLLISION", "_DRIFT",
                                                 "_AMBIGUOUS", "_RECORDED", "_APPLIED",
                                                 "_REPRODUCIBLE", "_VACUOUS", "_NOT_FINAL",
                                                 "_ADDITIVE", "_NOT_FROZEN", "_DERIVED",
                                                 "_DIVERGENCE", "_EXACTLY", "_NOT_ACCEPTED",
                                                 "_UNFROZEN", "_BY_BUILD"))
             and t not in code_tokens), [])

arrow = [i + 1 for i, l in enumerate(lines) if "→" in l]
note("lines containing the forbidden '→' token", arrow)

# ------------------------------------------------------- placeholder/privacy
ph = []
for tok in ("TODO", "TBD", "FIXME", "XXX", "PLACEHOLDER", "<placeholder>"):
    for i, l in enumerate(lines):
        if re.search(r"\b%s\b" % re.escape(tok), l):
            ph.append((i + 1, tok))
check("placeholder markers", ph, [])
check("absolute local user paths", sorted(set(re.findall(r"/Users/[A-Za-z0-9._-]+", text))), [])
check("absolute home paths", sorted(set(re.findall(r"~/[A-Za-z0-9._-]+", text))), [])

# ------------------------------------------------------- §16.2 closure domains
rev2 = open("docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md").read()
fr   = open("docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md").read()
mb_ids = sorted(set(re.findall(r"\bMB-(\d+)\b", rev2)), key=int)
pmb_ids = sorted(set(re.findall(r"\bP-MB-(\d+)\b", fr)), key=int)
check("revision-2 closeout enumerates MB-1..MB-13",
      [i for i in mb_ids if 1 <= int(i) <= 13], [str(i) for i in range(1, 14)])
check("final-review closeout enumerates P-MB-1..P-MB-18",
      [i for i in pmb_ids if 1 <= int(i) <= 18], [str(i) for i in range(1, 19)])

# ---------------------------------------- edit-1: revision-4 changed-section list
def git(*a):
    return subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout


REV3_END = "6b4ee26483ccadb399483f039d3901d00740f42a"   # last revision-3 commit
PRE_FINAL = "3dd8e16ef860be3241f373f01696bae08188876c"
COMMIT    = "b3056550666bb683fb9715d691e2f05c75dc8d49"

# Compare each section's OWN body (heading -> next heading of any level) across revisions.
def secmap(rev):
    ls = git("show", f"{rev}:{SPEC}").split("\n")
    heads = []
    for i, l in enumerate(ls):
        m = re.match(r"^(#{2,4}) (\d+(?:\.\d+)?)\b", l)
        if m:
            heads.append((i, m.group(2)))
    out = {}
    for k, (i, hid) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(ls)
        out[hid] = "\n".join(ls[i:end]).strip()
    return out


old_map, new_map = secmap(REV3_END), secmap(COMMIT)
observed_sections = {h for h in set(old_map) | set(new_map)
                     if old_map.get(h) != new_map.get(h)}
declared = {"1.1", "3.1", "3.3", "4.2", "4.3", "4.4", "4.5", "5.1", "5.2", "6",
            "8.3", "8.4", "8.6", "8.7", "9.3", "11", "12.2", "12.3", "12.4",
            "12.5", "12.6", "13.1", "14.2", "14.3", "15", "16", "17"}
note("revision-4 changed sections (observed, by section-body diff)", sorted(observed_sections))
uncovered = sorted(h for h in observed_sections
                   if h not in declared and h.split(".")[0] not in declared)
extra = sorted(d for d in declared
               if not any(h == d or h.startswith(d + ".") for h in observed_sections))
check("edit-1: changed sections absent from §1.1's declared list", uncovered, [])
check("edit-1: declared sections with no observed change", extra, [])

# ---------------------------------------- edit-2 / spec-history correction
cur_blob = git("rev-parse", f"{COMMIT}:{SPEC}").strip()
pre_blob = git("rev-parse", f"{PRE_FINAL}:{SPEC}").strip()
check("spec blob at subject commit", cur_blob, EXPECT_BLOB)
check("spec blob at 3dd8e16 (pre-final candidate) differs from final",
      pre_blob != EXPECT_BLOB, True)
history = []
for c in git("log", "--format=%H", "--reverse", "--", SPEC).split():
    history.append((c, git("rev-parse", f"{c}:{SPEC}").strip()))
carriers = [c for c, b in history if b == EXPECT_BLOB]
check("commits whose spec blob == dc5c2a33", carriers, [COMMIT])
check("dc5c2a33 occurs anywhere else in the object graph",
      git("log", "--all", f"--find-object={EXPECT_BLOB}", "--format=%H").split(), [COMMIT])
note("spec blob history", [(c[:8], b[:8]) for c, b in history])

# design-ruling authority path history (§14.3 edit-2 claim)
RULING = "docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md"
for sha, label in ((REV3_END, "revision-3 end"), (COMMIT, "subject")):
    has = subprocess.run(["git", "cat-file", "-e", f"{sha}:{RULING}"]).returncode == 0
    note(f"design-ruling path exists at {label}", has)
introducing = git("log", "--format=%H", "--diff-filter=A", "--", RULING).split()
check("design-ruling path introduced by revision 3's turn",
      [c[:8] for c in introducing], [REV3_END[:8]])
changed_r4 = git("log", "--format=%H", f"{REV3_END}..{COMMIT}", "--", RULING).split()
check("design-ruling path byte-unchanged by revision 4", changed_r4, [])

# ------------------------------------------------------------------ report
w = max(len(r[0]) for r in results)
fails = 0
for n, o, e, v in results:
    if v == "FAIL":
        fails += 1
    print(f"{n:<{w}}  observed={str(o)[:52]:<52} expected={str(e)[:52]:<52} {v}")
print()
print(f"PARENT_BATTERY: {'PASS (0 failures)' if fails == 0 else f'FAIL ({fails} failures)'}")
print(f"blob={blob(SPEC)}")
print(f"sha256={sha256(raw)}")
print(f"lines={len(lines)-1}")
sys.exit(1 if fails else 0)
