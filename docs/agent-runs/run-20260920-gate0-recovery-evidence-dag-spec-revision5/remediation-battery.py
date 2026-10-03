#!/usr/bin/env python3
"""Revision-5 surgical-remediation pre-freeze / post-freeze verification battery.

Read-only. Written from scratch this turn by the parent. Re-derives, independently of
any subagent, the properties the two blockers require, plus the unchanged surfaces.
"""
import hashlib
import os
import re
import subprocess
import sys

ROOT = "/Users/yusuf/Repos/video-intelligence-pipeline-gate0"
SPEC = "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"
REV3 = "6b4ee26483ccadb399483f039d3901d00740f42a"
REV4 = "b3056550666bb683fb9715d691e2f05c75dc8d49"
REV1 = "a90ab35d2ade78c4e9b2df57837d40f364dee3ef"
REV2 = "01d479440fa303bfd9e663d732f36b369c65f00c"
PREFINAL = "3dd8e16ef860be3241f373f01696bae08188876c"
REV4_INTER = ["95547c7c1432e38bc9105d0f0d2ec3d1d154167f",
              "2d21685795822c23157a234614d7d5bf0245ff2e",
              "1b76bf7f70a9f8e99698794ad5c307ab6acc2b99",
              "d71097eb622a4d2c95b23ef75c81fd4a211792f2"]

R = []
def rec(name, observed, expected, ok=None):
    if ok is None:
        ok = (observed == expected)
    R.append((name, repr(observed)[:70], repr(expected)[:70], "PASS" if ok else "FAIL"))
    return ok

def info(name, observed):
    R.append((name, repr(observed)[:70], "-", "INFO"))

def note(name, observed, ok):
    R.append((name, repr(observed)[:70], "-", "PASS" if ok else "FAIL"))

def sh(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=True).stdout

def blob_at(commit):
    return sh("git", "show", f"{commit}:{SPEC}")

def wt_text():
    with open(os.path.join(ROOT, SPEC), "r", encoding="utf-8") as fh:
        return fh.read()

# ---------------------------------------------------------------- identity
text = wt_text()
blob = sh("git", "hash-object", SPEC).strip()
sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
lines = text.count("\n")
info("SPEC blob", blob)
info("SPEC sha256", sha)
info("SPEC lines", lines)
rec("SPEC_MODIFIED by this remediation (blob differs from b305655)",
    blob != sh("git", "rev-parse", f"{REV4}:{SPEC}").strip(), True)

# ------------------------------------------------------- MB-C1 machinery
HEAD = re.compile(r"^#{2,4} +([0-9]+(?:\.[0-9]+)*)\.? ")

def sections(t):
    ls = t.split("\n")
    marks = [(m.group(1), i) for i, l in enumerate(ls) for m in [HEAD.match(l)] if m]
    out = {}
    for j, (num, i) in enumerate(marks):
        end = marks[j + 1][1] if j + 1 < len(marks) else len(ls)
        out[num] = "\n".join(ls[i:end])
    return out

def changed_set(a_text, b_text):
    o, n = sections(a_text), sections(b_text)
    got = set()
    for num in set(o) | set(n):
        if num not in o or num not in n:
            got.add(num)
        elif hashlib.sha256(o[num].encode()).hexdigest() != hashlib.sha256(n[num].encode()).hexdigest():
            got.add(num)
    return got

def sortkey(s):
    return [int(x) for x in s.split(".")]

declared = set("1.1 3.1 3.3 4.2 4.3 4.4 4.5 5.1 5.2 6 8.3 8.4 8.6 8.7 9.3 11 12.2 12.3 "
               "12.4 12.5 12.6 13.1 14.2 14.3 15 16 17".split())

# --- OLD SUBJECT: the exhaustive assertion is falsifiable
old_text = blob_at(REV4)
old_changed = changed_set(blob_at(REV3), old_text)
old_omitted = sorted(old_changed - declared, key=sortkey)
old_spurious = sorted(declared - old_changed, key=sortkey)
rec("MB-C1 OLD: changed-but-omitted", old_omitted, ["1", "2.2", "3.2", "4.1"])
rec("MB-C1 OLD: declared-but-unchanged", old_spurious, ["4.2", "8.7"])

# the OLD declaration literally contains the universal claim
old_claim = re.search(r"every section this revision changed is ([^|]*?) \|", old_text)
note("MB-C1 OLD: universal claim present in §1.1 row 16", bool(old_claim), bool(old_claim))

# the OLD declared list matches no plausible base
bases = {"rev1": REV1, "rev2": REV2, "rev3": REV3, "prefinal": PREFINAL}
bases.update({f"rev4i{i}": c for i, c in enumerate(REV4_INTER)})
matches = []
for label, c in bases.items():
    cs = changed_set(blob_at(c), old_text)
    if cs == declared:
        matches.append(label)
rec("MB-C1 OLD: bases where declared list is exactly right", matches, [])

# --- NEW SUBJECT (only meaningful after the edit): no literal exhaustive list
NEEDLES = [
    "every section this revision changed",
    "every section this revision changes",
    "all sections this revision changed",
    "complete list of sections changed",
]
present = [n for n in NEEDLES if n.lower() in text.lower()]
rec("MB-C1 NEW: literal universal changed-section phrases present", present, [])

# any sentence that enumerates >= 8 section tokens in one clause is an exhaustive-list smell
smells = []
for i, l in enumerate(text.split("\n"), 1):
    if re.search(r"[Ee]very section|all sections", l) and re.search(r"§[0-9]", l):
        smells.append(i)
rec("MB-C1 NEW: exhaustive-list smell lines", smells, [])

# the declared-list membership check is now vacuous (no list) but must still be non-contradictory
new_changed = changed_set(blob_at(REV3), text)
if present:
    info("MB-C1 NEW: (universal claim still present; new rev4 changed set)", sorted(new_changed, key=sortkey))
    rec("MB-C1 NEW: declared-list check skipped (list still present)", True, False)
else:
    rec("MB-C1 NEW: no exhaustive list to contradict", True, True)

# --------------------------------------------- FV2-B1 / retention machinery
def row_of(table_id, n):
    """Return the nth markdown table row (1-based, data rows) after a 'table is TABLE-X' anchor."""
    return None

# P20's two retention modes must both be named in §5.2 and §9.5
p20_row = [l for l in text.split("\n") if l.startswith("| **P20**")]
rec("FV2-B1: exactly one P20 row", len(p20_row), 1)
p20 = p20_row[0] if p20_row else ""
rec("FV2-B1 P20 names RETAINED_OBJECT", "RETAINED_OBJECT" in p20, True)
rec("FV2-B1 P20 names RETAINED_SEAL_TIME_MEASUREMENT_ONLY",
    "RETAINED_SEAL_TIME_MEASUREMENT_ONLY" in p20, True)

sec95 = sections(text).get("9.5", "")
rec("FV2-B1 §9.5 names RETAINED_OBJECT", "RETAINED_OBJECT" in sec95, True)
rec("FV2-B1 §9.5 names RETAINED_SEAL_TIME_MEASUREMENT_ONLY",
    "RETAINED_SEAL_TIME_MEASUREMENT_ONLY" in sec95, True)
rec("FV2-B1 §9.5 keeps the §9.4 arm references", "§9.4" in sec95, True)

# the closed measurement-only set: exactly the two elided-member digests
closed = ["requirements_blob_sha256", "cms_signature_blob_sha256"]
for i, m in enumerate(closed, 1):
    rec(f"FV2-B1 closed-set member {i} declared ({m})", m in text, True)
rec("FV2-B1 closed set declared exhaustive",
    bool(re.search(r"exhaustive\*?\*? set\s+`MEASUREMENT_ONLY_DIGEST_KEYS`|entire declared membership is exactly two", text)), True)
rec("FV2-B1 exactly two members claimed",
    bool(re.search(r"exactly two members", text)), True)

# no ordinary retained-object digest may escape by self-declaring measurement-only:
esc = None
for sent in re.split(r"(?<=\.)\s+", text.replace("\n", " ")):
    if "measurement-only" in sent and re.search(r"cannot escape|is refused|mode B is \*\*refused\*\*", sent):
        esc = sent
        break
note("FV2-B1 anti-masquerade sentence present", bool(esc), bool(esc))

# EVIDENCE_NOT_RETAINED must remain reachable for genuinely missing required evidence
enr = [l for l in text.split("\n") if l.startswith("| `EVIDENCE_NOT_RETAINED`")]
rec("FV2-B1 EVIDENCE_NOT_RETAINED row exists", len(enr), 1)
if enr:
    note("FV2-B1 EVIDENCE_NOT_RETAINED still describes an unreached retained home",
         "no retained" in enr[0].lower() or "unresolved" in enr[0].lower() or "does not resolve" in enr[0].lower(),
         ("no retained" in enr[0].lower() or "unresolved" in enr[0].lower() or "does not resolve" in enr[0].lower()))

# gate row 16 must distinguish the two resolutions (scoped to §14.2 only)
sec142 = sections(text).get("14.2", "")
g16 = [l for l in sec142.split("\n") if re.match(r"^\| 16 \|", l)]
rec("FV2-B1 gate row 16 present in §14.2", len(g16), 1)
if g16:
    g = g16[0]
    rec("FV2-B1 gate row 16 names retained-object resolution",
        "retained-object" in g or "retained object" in g, True)
    rec("FV2-B1 gate row 16 names retained measurement-record resolution",
        "measurement-record" in g or "measurement record" in g, True)
    rec("FV2-B1 gate row 16 no bare 'every digest resolves'",
        "every digest resolves" in g, False)

# ------------------------------------------------- §10.4 cross-generation chain
sec104 = sections(text).get("10.4", "")
rec("§10.4 cross-generation 'consuming generation' chain REMOVED",
    "consuming generation" in sec104, False)
rec("§10.4 no previous-generation S10 digest obligation",
    bool(re.search(r"digest of the (first )?consuming generation|previous-generation|prior generation's `S10`", sec104)), False)
p17 = [l for l in text.split("\n") if l.startswith("| **P17**")]
rec("P17 row exists", len(p17), 1)
if p17:
    rec("P17 one-shot consumption semantics REMOVED",
        "one-shot" in p17[0].lower() or "consuming generation" in p17[0].lower(), False)
    rec("P17 records decision_record_id", "decision_record_id" in p17[0], True)
    rec("P17 records resolved design-record blob digest", "digest" in p17[0], True)

# ------------------------------------------------------ unchanged surfaces
def sha_of_section(t, num):
    s = sections(t).get(num)
    return hashlib.sha256(s.encode()).hexdigest() if s else None

old_text = blob_at(REV4)
# Surfaces that must be BYTE-IDENTICAL to the pre-remediation subject.
for num, label in [("8.4", "B1/S8 exact-byte model"), ("9.7", "entitlement allowlist constants"),
                   ("12.4", "normative privacy rule"), ("10.2", "B1 normative constant"),
                   ("8.5", "CodeDirectory identity"), ("12.3", "raw-discovery prohibition"),
                   ("12.2", "S1 closed render-input set"), ("10.1", "runtime-policy separation")]:
    same = sha_of_section(text, num) == sha_of_section(old_text, num)
    rec(f"UNCHANGED {label} (§{num})", same, True)

# Surfaces CORRECTED by this remediation: they must differ, and carry the new semantics.
for num, label in [("1.1", "revision-history row 16"), ("9.5", "retention rule"),
                   ("10.4", "design-record recording"), ("12.5", "not-retained statement")]:
    changed = sha_of_section(text, num) != sha_of_section(old_text, num)
    rec(f"CORRECTED {label} (§{num})", changed, True)

sec87 = sections(text).get("8.7", "")
rec("CORRECTED §8.7 measurement-only class narrowed to the two recorded digests",
    ("MEASUREMENT_ONLY_DIGEST_KEYS" in sec87) and ("outside `P20`'s domain" in sec87), True)
rec("CORRECTED §8.7 keeps the INDEPENDENTLY_RE_VERIFIABLE class intact",
    "INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES" in sec87 and "retained exact `S8` bytes" in sec87, True)
rec("§8.7 still states the retained-digest-of-elided-object rule",
    "A retained digest of an elided object is evidence of the digest recorded at seal time" in text, True)

# Requirements / CMS bytes remain unretained as bytes; only their digests are retained.
sec124 = sections(text).get("12.4", "")
rec("§12.4 Requirements/CMS digests retained in identity.json (text unchanged)",
    "Requirements blob digest (special slot −2) and CMS blob digest" in sec124, True)
rec("§12.4 keeps the NOT RETAINED rows for the requirement expression",
    "designated-requirement expression | **NOT RETAINED**" in sec124, True)

# P12 unchanged and still meaningful
p12 = [l for l in text.split("\n") if l.startswith("| **P12**")]
rec("P12 row unchanged", p12, [l for l in old_text.split("\n") if l.startswith("| **P12**")])
rec("P12 still binds elided member's recorded digest to its slot",
    "every elided member's recorded digest equals its slot or declared derived binding" in p12[0], True)

# B1 constant unchanged and unique-valued
b1 = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"
rec("B1 constant occurrences", text.count(b1), 2)

# the graph / predicate / gate model is untouched
g_old = old_text
for label, pattern in [("TABLE-EDGES rows", r"^\| \d+ \| `S\d+` \| `S\d+` \|"),
                       ("TABLE-PREDICATES rows", r"^\| \*\*P\d+[a-c]?\*\* \|"),
                       ("TABLE-CODES rows", r"^\| `[A-Z_]+` \|"),
                       ("TABLE-TIER1-GATE rows", r"^\| \d+ \| ")]:
    a = len(re.findall(pattern, g_old, re.M))
    b = len(re.findall(pattern, text, re.M))
    rec(f"GRAPH/MODEL {label} unchanged", b, a)

# P22 / P23 unchanged text
for pid in ("P22", "P23"):
    a = [l for l in g_old.split("\n") if l.startswith(f"| **{pid}**")]
    b = [l for l in text.split("\n") if l.startswith(f"| **{pid}**")]
    rec(f"{pid} row unchanged", b, a)

# A' selection statement unchanged
sel_a = "**Selected architecture:** **A′**"
rec("A′ selection statement present", sel_a in text, True)

print()
for name, obs, exp, status in R:
    flag = "" if status == "PASS" else ("  <-- FAIL" if status == "FAIL" else "")
    print(f"{name:<72} {status}{flag}")
    if status == "FAIL":
        print(f"    observed={obs}")
        print(f"    expected={exp}")
nf = sum(1 for r in R if r[3] == "FAIL")
print(f"\nREVISION5_BATTERY: {'PASS' if nf == 0 else 'FAIL'} ({nf} failures)")
print(f"blob={blob}\nsha256={sha}\nlines={lines}")
sys.exit(1 if nf else 0)
