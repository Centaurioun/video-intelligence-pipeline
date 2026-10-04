# RA7 — `CV6-3-F1` false-universal root-cause and deletion-sufficiency review (REVIEW_ONLY)

## 0. Lane identity

| Field | Value |
|---|---|
| `run_id` | `run-20260920-gate0-recovery-evidence-dag-spec-revision7` |
| `lane_id` | `RA7-false-universal-root-cause` |
| Lane branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/RA7-false-universal-root-cause` |
| Base SHA (frozen, common to all lanes) | `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` |
| Worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/RA7-false-universal-root-cause` |
| Write mode | `REVIEW_ONLY` — this memo is the only file written; the spec is **not** edited |
| Model / reasoning contract | `deepseek-flash` / `high` (no self-escalation, no nested delegation) |
| `EFFECTIVE_MODEL` | `deepseek-flash` (`deepseek-official`) / `reasoningEffort=high` — observed, see §8 |

Subject: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit
`70ed8b67437a562d4fbe57193b1e3929822c6db6` (`gate0(spec-r6): revision-6 spec-representation remediation - spec freeze`),
blob `93f334a07625a6ef74082c7c14b2ea156d36e969`, 1501 lines / 143785 bytes.

### 0.1 Frozen-byte verification (freeze claim independently reproduced)

```
$ S=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git rev-parse 70ed8b67:$S
93f334a07625a6ef74082c7c14b2ea156d36e969          # matches the stated blob
$ shasum -a 256 "$S"                                # worktree
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
$ git show 70ed8b67:$S | shasum -a 256              # frozen
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f   # identical
$ wc -l "$S"                                        # 1501
$ wc -c "$S"                                        # 143785
```

The worktree bytes at base `a7cbe6ab` are byte-identical to the revision-6 freeze blob. All line numbers, byte
offsets and quotations below are re-derived from those bytes, not copied from any parent or prior memo.

---

## 1. The exact false claim

### Verdict: **REPRODUCED**

The claim is the whole `**Authority citation form.**` paragraph, **lines 249–255**.

```
$ grep -n "Authority citation form" "$S"
249:**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
```

Exact paragraph bytes (14-decimal byte offsets, 0-based, half-open), computed by walking `b.split(b'\n')`:

| Object | Lines | Byte range | Bytes | Note |
|---|---|---|---|---|
| Paragraph text | 249–255 | `[22492, 23164)` | 672 | content of the seven lines, no trailing newline |
| Paragraph as a line block | 249–255 | `[22492, 23165)` | 673 | incl. terminating `\n` |
| **Proposed deletion target** | **249–256** | **`[22492, 23166)`** | **674** | paragraph + its following blank separator line 256 |
| False universal sentence | 249–251 | `[22492, 22703)` | 211 | `…and that identity **is**\nauthority.` |

```
$ python3 -c "b=open('$S','rb').read(); print(repr(b[22492:23164].decode()))"
"**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the\ntable's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**\nauthority. An inline **section number** written beside a stable identity — and the `Section (navigational)`\ncolumn of §17's directory — is **navigational prose only**: it is not itself authority, it may drift as the\ndocument is reorganised, and no closure duty attaches to it. Where a row's authority is a set declared in\nprose rather than a table, that row names the section declaring the set and is counted as citing a\nprose-set authority (§3.2, §4.3)."
```

The paragraph carries **two** rules:

* **(i) the false universal** — lines 249–251: *"Where a derived fact's authority is a table, that authority is
  cited by the table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity
  **is** authority."*
* **(ii) the section-number-status rule** — lines 251–255: *"An inline **section number** written beside a stable
  identity — and the `Section (navigational)` column of §17's directory — is **navigational prose only**: it is
  not itself authority, it may drift as the document is reorganised, and no closure duty attaches to it. Where a
  row's authority is a set declared in prose rather than a table, that row names the section declaring the set
  and is counted as citing a prose-set authority (§3.2, §4.3)."*

Rule (i) is quantified over **every derived fact whose authority is a table**. Its only declared exception
(lines 253–255) covers rows whose authority is a **prose set**. Rule (i) is therefore falsified by any row whose
authority **is** a table but whose citation names a section instead of a stable identity — see §2.

---

## 2. Mechanical classification of all twelve `Authority for the echo` cells

### Verdict: **8 / 2 / 2** — re-derived independently

```
$ python3 - <<'PY'
import re
S="docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"
lines=open(S,encoding='utf-8').read().split('\n')
rows=[]
for i in range(256,275):
    ln=lines[i]
    if ln.startswith('|') and 'Quantity' not in ln and not set(ln.replace('|','').strip())<=set('-: '):
        rows.append((i+1,[c.strip() for c in ln.strip().strip('|').split('|')]))
rows=rows[:12]
stable=prose=no_id=0
for ln,c in rows:
    auth=c[2]; ids=re.findall(r'TABLE-[A-Z0-9-]+',auth)
    if ids: stable+=1
    elif 'row count' in auth: no_id+=1
    else: prose+=1
print("total",len(rows),"stable",stable,"prose",prose,"table-no-id",no_id)
PY
total 12 stable 8 prose 2 table-no-id 2
```

| # | Line | Quantity | Authority for the echo (verbatim) | Class |
|---|---|---|---|---|
| 1 | 259 | Nodes | `` row count of `TABLE-NODES` (§3.1) `` | STABLE_ID |
| 2 | 260 | Conditional nodes | `§3.2` | PROSE_SET |
| 3 | 261 | Stages | `` row count of `TABLE-STAGES` (§4.1) `` | STABLE_ID |
| 4 | **262** | **Sub-stages** | **`row count of the §4.2 sub-stage table`** | **TABLE_NO_STABLE_ID** |
| 5 | 263 | Rank groups | `distinct ranks in §4.3` | PROSE_SET |
| 6 | 264 | Dependency edges | `` row count of `TABLE-EDGES` (§4.4) `` | STABLE_ID |
| 7 | 265 | Declared non-edges | `` row count of `TABLE-NONEDGES` (§4.5) `` | STABLE_ID |
| 8 | 266 | Predicates | `` row count of `TABLE-PREDICATES` (§5.2) `` | STABLE_ID |
| 9 | 267 | Distinct failure codes | `` row count of `TABLE-CODES` (§13.1) `` | STABLE_ID |
| 10 | 268 | Verification checks | `` row count of `TABLE-VERIFICATION-CHECKS` (§15) `` | STABLE_ID |
| 11 | 269 | Tier-1 gate rows | `` row count of `TABLE-TIER1-GATE` (§14.2) `` | STABLE_ID |
| 12 | **270** | **Load-bearing machine-readable tables** | **`row count of the table directory in §17 (each row names one stable table id)`** | **TABLE_NO_STABLE_ID** |

**Envelope counts:** `STABLE_ID_CELLS = 8`, `PROSE_SET_CELLS = 2`, `TABLE_NO_STABLE_ID_CELLS = 2`.

**Name the last group exactly:** *table-authority cells with no stable identity cited* — cells 4 (`Sub-stages`)
and 12 (`Load-bearing machine-readable tables`). Both have a **table** as their authority, so neither falls under
the paragraph's only declared exception (prose-set authorities, lines 253–255). The universal is therefore **false
for 2 of the 10 table-authority cells** (2 of 12 cells overall). Read as a normative requirement it is
**unsatisfiable** for cell 12 — see §3.

---

## 3. The two non-citing cells are semantically CORRECT as written

### Verdict: **BOTH CORRECT** — the defect is the universal, not the cells

**Q1 — Does the §4.2 sub-stage table have a stable identity of its own under §17's directory? NO.**

```
$ awk 'NR>=1468 && NR<=1477' "$S"          # §17 table directory, all data rows
| `TABLE-NODES` | artifact-model node table | §3.1 |
| `TABLE-STAGES` | the stage table and the sub-stage table | §4.1, §4.2 |
| `TABLE-EDGES` | dependency edge table — the sole graph of record; realises invariant `I-1` | §4.4 |
| `TABLE-NONEDGES` | declared non-edges at shared ranks; realises invariant `I-2` | §4.5 |
| `TABLE-PREDICATES` | predicate table | §5.2 |
| `TABLE-CODES` | failure vocabulary | §13.1 |
| `TABLE-TIER1-GATE` | the `N8` required Tier-1 implementation phase | §14.2 |
| `TABLE-VERIFICATION-CHECKS` | verification checks | §15 |
```

§17 maps **one** id, `TABLE-STAGES`, to **two** tables ("the stage table **and** the sub-stage table", §4.1 **and**
§4.2). No id denotes the §4.2 sub-stage table alone. A citation of `TABLE-STAGES` would be ambiguous between the
9-row stage table and the 5-row sub-stage table, so the section-scoped citation in cell 4 is the **accurate** form.

```
$ awk 'NR>=297 && NR<=303' "$S"     # header 297, separator 298, 5 data rows 299-303
| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N4a` | ... |
| `N4b` | ... |
| `N6a` | ... |
| `N6b` | ... |
| `N6c` | ... |
$ awk 'NR>=299 && NR<=303 && /^\|/' "$S" | wc -l
5
```

The check that consumes this echo agrees: `V-2` (line 1368) reads *"count the `N`-rows of §4.1 and §4.2, and the
conditional nodes declared in §3.2; compare each with §3.3"* — i.e. the instrument itself cites **§4.1 and §4.2**,
never a stable id, exactly as cell 4 does.

**Q2 — Does the §17 table directory have a stable identity of its own? NO.**

The directory's eight data rows **are** the stable identities; the directory is not one of its own rows, and no
ninth identity exists.

```
$ grep -oE 'TABLE-[A-Z0-9-]+' "$S" | sort -u
TABLE-CODES
TABLE-EDGES
TABLE-NODES
TABLE-NONEDGES
TABLE-PREDICATES
TABLE-STAGES
TABLE-TIER1-GATE
TABLE-VERIFICATION-CHECKS          # exactly 8 distinct ids, all of them directory *rows*
```

The consuming check agrees: `V-15` (line 1381) reads *"mechanically count the load-bearing machine-readable tables
named in §17"* — a count over the directory's rows, not a citation of a directory id. Cell 12's parenthetical
*"(each row names one stable table id)"* is exactly right: the rows carry ids, the directory does not.

**Conclusion.** Both non-citing cells describe their table authority by section because **no stable identity exists
for either subject**. They are correct as written and must not be edited. The sole false element is the universal
that fails to admit them.

---

## 4. Contradiction with §1.1.F

### Verdict: **CONTRADICTION CONFIRMED**

**§1.1.F, lines 86–88 (byte range `[7348, 7663)`, quoted verbatim):**

> **F. Explicit non-claims.** This section does **not** claim, and no other section of this specification may
> claim, that: all sections changed; every change is listed; **every authority cell of any table uses one
> particular form**; all previous defects are listed here; or any other derived or exhaustive property of Git
> history.

**§3.3 paragraph, lines 249–251:**

> **Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the table's
> **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is** authority.

§1.1.F prohibits **any** section from claiming *"every authority cell of any table uses one particular form"*. The
§3.3 sentence is a conditional universal over authority cells — *"where the authority is a table, it is cited by
the stable identity"* — which is precisely a claim that table-authority cells use one particular citation form. It
is falsified by cells 4 and 12 (§2), so it is both **prohibited by §1.1.F** and **false about the table it
governs**. This is self-contradiction within revision 6: the same revision added §1.1.F and the offending
paragraph.

---

## 5. Sufficiency proof for deleting the paragraph

### 5.1 Does the §3.3 table remain fully interpretable row-by-row without the paragraph? **YES.**

The §3.3 preamble, **lines 237–247**, must carry that meaning — and it does. Quoted verbatim:

> **Every count in the table below is a non-normative *echo* of its declared authority, which is a table in this
> document for every row except the two whose authority is a set declared in prose** — the `Conditional nodes` set
> of §3.2 and the `Rank groups` set of the §4.3 rank assignment, both still checked by their own `Checked by` row.
> The normative content of each closure surface is that authority itself; the count exists only so a reader can see
> the shape, and each declared value is independently re-derived from its authority by **the count-bearing check
> named in its own `Checked by` cell** — not by a single blanket check. **No declared count may be treated as the
> authority for its own table, and — as a general rule for every derived fact in this document — a value that can
> be derived from a normative table must not be restated in prose unless a named mechanical check re-derives it
> from that table.** If a later revision adds or removes a row, the table changes and the echo is corrected by
> re-derivation — never the reverse. The stable table identities are defined in §17.

That preamble independently supplies every ingredient the deleted paragraph was thought to supply:

1. **echo semantics** — the count is non-normative and the authority is the declared authority;
2. **the two prose-set exceptions** — `§3.2` and `§4.3`, matching cells 2 and 5 exactly;
3. **per-row instrument binding** — each row is re-derived by the check in its own `Checked by` cell;
4. **where stable identities live** — *"The stable table identities are defined in §17."* (line 247), which the
   deletion does not touch.

Each of the 8 stable-id cells resolves through §17's directory (a `TABLE-*`→table map), and §4.1/§4.4/§4.5/
§5.2/§13.1/§14.2/§15 each self-identify their own table (`§4.1`: *"**That table is `TABLE-STAGES`.**"*, line 290,
etc.). The two non-citing cells resolve by section exactly as their consuming checks (`V-2`, `V-15`) do (§3). No
row's meaning depends on the deleted paragraph.

### 5.2 Does anything else cite the deleted paragraph? **Exactly one dependent clause — §17's preamble.**

```
$ grep -n "Authority citation form" "$S"
249:**Authority citation form.** ...                        # the paragraph itself — the ONLY hit

$ grep -n "navigational" "$S"
251:authority. An inline **section number** written beside a stable identity — and the `Section (navigational)`
252:column of §17's directory — is **navigational prose only**: it is not itself authority, it may drift as the
1464:row counts of the individual tables are **not** restated here. The `Section (navigational)` column is
1465:navigational prose only, in the sense §3.3 states: it is **not** authority and no closure duty attaches to

$ grep -n "§3.3 states" "$S"
1465:navigational prose only, in the sense §3.3 states: it is **not** authority and no closure duty attaches to
```

Every other `§3.3` reference in the frozen file — `grep -n "3\.3"` returns lines 235 (heading), 1178, 1237, 1262,
1363, 1367–1381, 1397, 1458, 1462, 1463, 1465 — points at §3.3's **declared echo table**, not at the paragraph.
The only pointer to the paragraph is **§17's table-directory preamble, line 1464–1466**:

> The `Section (navigational)` column is navigational prose only, **in the sense §3.3 states**: it is **not**
> authority and no closure duty attaches to it.

Simulation of a bare deletion proves this becomes a **dangling cross-reference**:

```
$ python3 - <<'PY'
b=open(S,'rb').read()
t=(b[:22492]+b[23166:]).decode()           # clean deletion of lines 249-256
print("'Authority citation form' count :", t.count("Authority citation form"))
print("DANGLING 'in the sense §3.3 states':", "in the sense §3.3 states" in t)
PY
'Authority citation form' count : 0
DANGLING 'in the sense §3.3 states': True
```

So the deletion has **one and only one** textual consequence outside its own range, and that clause must be
rewritten in the same edit. This is why the repair is "delete the paragraph **and** localise rule (ii) in §17".

### 5.3 Does the deletion lose a load-bearing rule? **Rule (i) NO; rule (ii) YES unless relocated.**

* **Rule (i) — the false universal — is load-bearing for nothing.** `grep -n "is authority"` returns only lines
  249 and 252 (both inside the paragraph); `grep -n "stable identity"` returns 247 (the retained §17 pointer), 250
  (the paragraph), 270 (cell 12's parenthetical) and two unrelated security uses (lines 724, 1066 — *"must never be
  used as a stable identity term"*). No other section reuses "the identity **is** authority". Deleting it removes
  a false, uninstrumented, self-contradictory claim and nothing else. (Beneficial side effect: the recorded
  non-blocking observation `OBS-A` — `TABLE-STAGES` carrying two denotations — is *weakened*, because identity no
  longer carries authority status; deletion introduces no new defect here.)
* **Rule (ii) — the section-number-status rule — must live somewhere.** It is not otherwise stated. It can live
  **lawfully in §17's own preamble**, replacing the dangling clause, because (a) §17 already owns the
  `Section (navigational)` column the rule is about, and (b) §17's preamble is a table-directory preamble, i.e. a
  local, table-scoped location, not a universal section about "authority cell form".

**Proposed exact relocation wording.** Replace the final sentence of §17's preamble (current line 1464–1466) —

> The `Section (navigational)` column is navigational prose only, in the sense §3.3 states: it is **not**
> authority and no closure duty attaches to it.

— **with:**

> The `Section (navigational)` column of this directory is navigational prose only: it is **not** authority and no
> closure duty attaches to it. The same status attaches to an inline section number written beside a stable table
> identity anywhere it appears in this document: it is navigational prose only, it is not itself authority, and it
> may drift as the document is reorganised.

**Why this is lawful.** It makes **no** claim about how authority cells cite their authority: no sentence in it
says that a table authority *is* cited by its stable identity, nor that any cell uses any particular form. It
asserts only the **status** of section numbers (non-authority, driftable, no closure duty) — a rule about section
numbers, which §1.1.F does not prohibit. It contains no universal over authority cells: it is scoped to *"the
`Section (navigational)` column of this directory"* and to *"an inline section number written beside a stable
table identity"*, i.e. conditional on a section number actually being present. It does not reintroduce rule (ii)'s
prose-set sentence either — that half of rule (ii) is already carried verbatim by §3.3's retained preamble
("every row except the two whose authority is a set declared in prose", lines 237–239), so it needs no relocation.

### 5.4 Sufficiency simulation (spec **not** modified; performed in memory)

```
$ python3 - <<'PY'
b=open(S,'rb').read(); ol=b.decode().split('\n')
MIN_S,MIN_E,CLN_E=22492,23165,23166
for label,(s,e),exp in (("MINIMAL [22492,23165)",(MIN_S,MIN_E),ol[:248]+ol[255:]),
                        ("CLEAN   [22492,23166)",(MIN_S,CLN_E),ol[:248]+ol[256:])):
    t=(b[:s]+b[e:]).decode(); tl=t.split('\n')
    print(label,"removed=%dB"%(e-s),"lines_after=%d"%len(tl),"content_preserved=%s"%(exp==tl))
    print("   §1.1.F intact=", 'every authority cell of any table uses one' in t,
          " preamble intact=", 'Every count in the table below is a non-normative *echo*' in t,
          " L247 id-pointer intact=", 'The stable table identities are defined in §17.' in t)
    print("   'Authority citation form'=", t.count('Authority citation form'),
          " DANGLING '§3.3 states'=", 'in the sense §3.3 states' in t)
PY
MINIMAL [22492,23165): removed=673B lines_after=1495 content_preserved=True
   §1.1.F intact= True  preamble intact= True  L247 id-pointer intact= True
   'Authority citation form'= 0  DANGLING '§3.3 states'= True
CLEAN   [22492,23166): removed=674B lines_after=1494 content_preserved=True
   §1.1.F intact= True  preamble intact= True  L247 id-pointer intact= True
   'Authority citation form'= 0  DANGLING '§3.3 states'= True
```

`content_preserved=True` means the post-deletion document is **byte-identical** to the frozen document outside
the deleted range — no collateral edit, no reflow, no count change. The §3.3 echo table survives with all **12
rows verbatim**, including both non-citing cells.

### 5.5 Sufficiency verdict

**YES.** `CV6-3-F1` is fully and only located in the `Authority citation form` paragraph (lines 249–255): the false
universal is the paragraph's rule (i); it is contradicted by exactly the two cells that paragraph fails to excuse;
it contradicts §1.1.F; it has no §15 instrument; and nothing outside the paragraph depends on it. Deleting
`[22492, 23166)` removes the claim entirely, leaves §1.1.F, the §3.3 preamble, the §3.3 table and the §17
directory untouched, and requires **no** change to either non-citing cell.

The deletion is sufficient **conditional on one non-optional companion edit**: rewriting §17's dangling *"in the
sense §3.3 states"* clause per §5.3, which simultaneously (a) removes the dangling pointer and (b) preserves rule
(ii). No other edit is needed.

---

## 6. Non-blocking review observation — `RA7-OBS-1` (independent of `CV6-3-F1`; disclosed for honesty)

`§15`'s honest-limits paragraph, **lines 1395–1397**, contains a parallel identity-binding universal:

> Every row of `TABLE-VERIFICATION-CHECKS` whose subject is a table is bound to **that table by identity**, and
> every count-bearing row (`V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`) **re-counts
> the table it names** and compares the result with §3.3's echo.

By the same reasoning as §3, `V-2`'s subject is the §4.1 **and** §4.2 tables (the latter has no stable id of its
own) and `V-15`'s subject is the §17 directory (no stable id of its own); `V-3`'s subject is the §4.3 rank set, a
**prose** set, which is therefore not a table it could "re-count". Read as strict universals, *"bound by
identity"* and *"re-counts the table it names"* are at least ambiguous for `V-2`, `V-3` and `V-15`.

This observation is **independent of the §3.3 paragraph**: it is pre-existing in the frozen bytes, is **not**
created, worsened or repaired by deleting lines 249–256, and is outside `CV6-3-F1`'s target and outside this
lane's write scope. It does **not** change `DELETION_SUFFICIENT`. It is recorded so a certifier does not treat the
§3.3 deletion as having closed the identity-*binding* wording class in §15; that class needs its own adjudication.

---

## 7. Higher-authority check

### Verdict: **NO higher authority requires stable-identity citation uniformity, a citation taxonomy, or a citation-form instrument**

```
$ for f in docs/architecture/CANONICAL_CONTRACTS.md \
           docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md \
           docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md \
           docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md; do
    for pat in "citation form" "authority cell" "one particular form" "stable identity" "stable table" "taxonomy" "uniform"; do
      printf "%-70s %-22s %s\n" "$(basename $f)" "$pat" "$(grep -icF "$pat" "$f")"; done; done
```

| Document | `citation form` | `authority cell` | `one particular form` | `stable identity` | `stable table` | `taxonomy` | `uniform` |
|---|---|---|---|---|---|---|---|
| `docs/architecture/CANONICAL_CONTRACTS.md` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `…2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `…2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `…rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The only `TABLE-` substring matches are false positives from the word *"immutable-"* /
*"immutable-identity"* (`…c2-hostname-resolver-evidence-design.md:1208`; `…v3-implementation-plan.md:1224`) plus
one unrelated plan revision-table row (`…v3-implementation-plan.md:21`). The ruling record's only `citation`
matches are *"continued citation of it by the governed specification"* (line 223) and the
`governing_spec_citation` field (line 255) — both about citing the ruling record itself. `CANONICAL_CONTRACTS.md`
contains none of these terms at all.

**No higher authority requires stable-identity citation uniformity, a citation taxonomy, or a citation-form
instrument.** Deleting the paragraph therefore does not contradict any higher authority; conversely, the
paragraph was not required by one.

---

## 8. Count neutrality and no new artifact

### Verdict: **COUNT_NEUTRAL = YES; no new identifier, table, `V`-row, predicate or failure code**

Because the §5.4 simulation proves the post-deletion document is **byte-identical outside `[22492, 23166)`**, every
count derived from those untouched bytes is trivially unchanged. Explicitly re-derived on the simulated
post-deletion text:

| Surface | Frozen | Post-deletion | Evidence |
|---|---|---|---|
| §3.3 declared echo values (12 cells) | 12 rows, values `12/0/9/5/10/28/3/29/29/21/21/8` | **identical, 12 rows verbatim** | §5.4 `content_preserved=True`; both non-citing cells intact |
| Distinct `TABLE-*` ids | 8 | **8** | `grep -oE 'TABLE-[A-Z0-9-]+' \| sort -u` |
| §17 directory rows (`V-15` echo) | 8 | **8** | deletion range is far below line 1468 |
| §15 `V`-rows (`V-13` echo) | 21 | **21** | `awk '/^## 15\./,/^## 16\./' \| grep -cE '^\| V-[0-9]+ \|'` |
| §5.2 `P`-rows (`V-8` echo) | 29 | **29** | `re.match(r'\| \*\*P\d+', l)` |
| §4.2 sub-stage data rows (`V-2` echo) | 5 | **5** | identical bytes |
| §1.1.F non-claim | present | **present** | §5.4 |

* **No new stable identifier** — the deletion adds no id; §17's eight rows are unchanged.
* **No new table** — no table is added; `V-15`'s echo stays 8.
* **No new `V`-row** — no check is added; `V-13`'s echo stays 21. (And none is needed: `CV6-3-F1` is closed by
  *removing* a claim, not by instrumenting one.)
* **No new predicate / failure code** — `TABLE-PREDICATES` and `TABLE-CODES` are untouched; no failing state
  survives that would need a code.
* **All twelve §3.3 declared echo values unaffected** — verified byte-level in §5.4.

---

## 9. Envelope

```
RA7_VERDICT = REPRODUCED
FALSE_CLAIM_EXACT = "**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is** authority." — frozen spec lines 249-251 (byte range [22492,22703)); whole paragraph lines 249-255 (byte range [22492,23164))
STABLE_ID_CELLS / PROSE_SET_CELLS / TABLE_NO_STABLE_ID_CELLS = 8 / 2 / 2
DELETION_SUFFICIENT = YES (the false universal is wholly contained in lines 249-255; byte-identical-preservation simulation of deleting [22492,23166) removes 'Authority citation form' (count 0) while leaving §1.1.F, the §3.3 preamble, all 12 echo rows (both non-citing cells verbatim) and the §17 directory untouched, so CV6-3-F1's false claim is fully closed and neither non-citing cell requires editing; conditional on the single non-optional companion rewrite in §17 noted below)
LOAD_BEARING_RULE_AT_RISK = rule (ii) — "An inline section number written beside a stable identity — and the `Section (navigational)` column of §17's directory — is navigational prose only: it is not itself authority ... no closure duty attaches to it" — relocate into §17's table-directory preamble by replacing the current dangling clause "The `Section (navigational)` column is navigational prose only, in the sense §3.3 states: it is **not** authority and no closure duty attaches to it." (frozen lines 1464-1466) with: "The `Section (navigational)` column of this directory is navigational prose only: it is **not** authority and no closure duty attaches to it. The same status attaches to an inline section number written beside a stable table identity anywhere it appears in this document: it is navigational prose only, it is not itself authority, and it may drift as the document is reorganised." (makes no claim about how authority cells cite their authority; no new universal)
HIGHER_AUTHORITY_REQUIRES_UNIFORMITY = NO (CANONICAL_CONTRACTS.md, C² rev-6 evidence design, revision-9 plan and the design ruling all return 0 hits for "citation form", "authority cell", "one particular form", "stable identity", "stable table", "taxonomy", "uniform")
COUNT_NEUTRAL = YES
EFFECTIVE_MODEL = deepseek-flash / reasoningEffort=high (provider deepseek-official), observed at <user-home>/.dsh/storages/session_projcache/sessions/8c73aec0-1961-4995-8678-4adaf9ac1587.json → record.rows.modelSelection.val.lastUsed = {"provider":"deepseek-official","model":"deepseek-flash","reasoningEffort":"high"}
```

Non-blocking extra observation: `RA7-OBS-1` (§6) — the §15 identity-*binding* wording at lines 1395–1397 is a
parallel, pre-existing universal whose truth is ambiguous for `V-2`/`V-3`/`V-15`; it is independent of
`CV6-3-F1`, is neither created nor repaired by the deletion, and is out of this lane's write scope.

---

## 10. Repair proposal (advisory only — this lane is REVIEW_ONLY; the spec was not modified)

1. **Delete** frozen lines 249–256, byte range `[22492, 23166)` (674 bytes) — the whole `**Authority citation
   form.**` paragraph plus its trailing blank separator. Equivalently delete lines 249–255 as `[22492, 23165)`
   and confirm exactly one blank line remains before the §3.3 table.
2. **Rewrite** the final sentence of §17's table-directory preamble (frozen lines 1464–1466) with the relocation
   wording in §5.3 / the envelope, removing the now-dangling *"in the sense §3.3 states"* and preserving rule (ii).
3. **Change nothing else.** Do not edit either non-citing cell; do not add stable identities, a table, a `V`-row, a
   predicate or a failure code; do not add a §15 instrument.
