# Lane `RC6-anti-selector-instrument` — anti-selector instrument verification (`I-12` / `V-12` / `V-18`)

**Lane:** `RC6-anti-selector-instrument` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Write mode:** `REVIEW_ONLY` — this memo is the only file this lane wrote. **No specification, authority
document, runtime code, script, test, plan or schema was modified.** No push. No nested delegation.
**Model/reasoning contract:** `deepseek-flash` / `high` (no self-escalation).
**Base SHA (frozen, common to all lanes):** `c25be902fbe5e541b90b56636679bc429693c03f`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/RC6-anti-selector-instrument`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RC6-anti-selector-instrument`
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (1395 lines),
blob `c35416c9d6b67418a18cfd504d3307f998dabd74`.
**Prohibited operations:** none performed (no build, signing, probe, network, dependency install, model
download; local git reads only).

---

## 0. Preflight — the subject is the frozen blob, and my worktree is clean

```
$ git -C <worktree> rev-parse HEAD
c25be902fbe5e541b90b56636679bc429693c03f
$ git -C <worktree> rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/RC6-anti-selector-instrument
$ git -C <worktree> rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1395 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ sha1sum docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
e5785ee6c7584426f2f5f9bd976e57f19117f253  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
$ diff <(git cat-file -p c35416c9d6b67418a18cfd504d3307f998dabd74) <spec>
IDENTICAL(exit 0)
$ git status --porcelain
(empty)
```

All three identities agree: base SHA `c25be902…`, spec blob `c35416c9…`, 1395 lines, line count and every
line number below are read from **base blob bytes identical to the worktree file**. The git toplevel of
this worktree is the lane directory, not the main checkout
(`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`), which was not touched.

**Revision-label observation (non-blocking, for the parent).** The frozen blob **self-titles as
`REVISION 4`** (line 1: "Design Specification — **REVISION 4**"; line 6: "Revision identity: **REVISION 4**"),
while this run's directory, the parent's contract, and the base commit's own certification artifacts call
the same bytes **revision 5**. This is the already-recorded stale-label finding in
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md` §4.3.
It matters only in that a revision-6 rewrite of `§9.5` should bind to the **blob**, not to the label.

---

## 1. The false attribution — per-instrument verdicts

### 1.1 The sentence under test (exact bytes)

`§9.5` "Mode B" condition 1, lines 740–747 (the claim is the last clause of lines 744–745):

```
1. **Closed membership.** Its recorded key is a member of the closed, verifier-derived, **exhaustive** set
   `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members:
   `requirements_blob_sha256` — the elided `Requirements` blob digest, bound as CodeDirectory special slot
   −2 — and `cms_signature_blob_sha256` — the elided `CMS-Signature` blob digest. That constant is the sole
   authority for its own membership. It is **not** a field of any artifact, and no artifact of this design
   carries a retention-mode, class or exemption field; such a field would violate `I-12`, `V-12` and `V-18`.
```

Test hypothesis: a bad actor adds a `retention_mode` field to a declared artifact field surface, and that
field is **consumed by `P20`**. Does each named instrument fire?

### 1.2 `I-12` (§6) — verdict **FALSE**

Exact instrument text (lines 441–442):

```
**I-11** evidence minimization (§12.1); **I-12** no unbound normative field (every field of every
declared schema in this document is consumed by a named predicate or by a named stage obligation).
```

`I-12` is a **boundness** rule, not a selector rule. Its predicate is "is this declared field consumed?",
and a `retention_mode` field consumed by `P20` (an existing predicate of `TABLE-PREDICATES`) **is**
consumed. `I-12` is therefore **satisfied**, and the attribution `I-12` is false.

Corroboration from the document's own history: the single recorded `I-12` violation in the revision
history is an **unbound** field — line 53: *"The revision-2 `generation_applicability` field had no
consuming predicate (`I-12` false)"*. So the document itself demonstrates that `I-12` fires on
*unboundedness*, not on selectorship.

### 1.3 `V-12` (§15) — verdict **FALSE**

Exact instrument text (line 1275):

```
| V-12 | **Reachability and consumer closure** | every §13.1 row has a non-empty `Reachable because` cell; every field declared in the schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4 names a predicate or a stage obligation that exists in this document; and every §3.1 node names ≥1 consumer in its own row | zero empty cells; zero unbound fields; zero nodes without a named consumer | `DOCUMENT_CHECK` |
```

- **Method:** for each declared field, require that it names a predicate or a stage obligation that exists.
- **Expected result:** zero empty cells; **zero unbound fields**; zero nodes without a named consumer.

A `retention_mode` field consumed by `P20` **names an existing predicate** (`P20` is a row of
`TABLE-PREDICATES`, §5.2). It is bound. `V-12`'s expected result is produced: **`V-12` PASSES**.
`V-12` never asks what the field *does*; it asks only whether it is *attached*. The attribution `V-12` is
false.

A second, independent reason: `V-12`'s declared method domain is "the schema tables of `§7.2`, `§7.3`,
`§7.4`, `§9.7` and `§12.4`". `§9.5` — the section making the claim — is **not** in `V-12`'s declared
domain. A field declared on a `§9.5`-adjacent surface would be outside `V-12`'s method entirely.

### 1.4 `V-18` (§15) — verdict **FALSE**

Exact instrument text (line 1281):

```
| V-18 | **B1 unconditional in this revision** | inspect **every declared field** of §7.2, §7.3, §7.4, §12 and every declared schema in this document, and require that **no field** is named or typed `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or `STANDING`; also require that no branch selector and no supersession machinery exists in `TABLE-EDGES`, `TABLE-PREDICATES`, §6 or `TABLE-CODES` | **zero bound occurrences** — no declared field carries any listed token. The instrument is **field-scoped, not text-scoped**: the tokens may occur as ordinary prose words, and such occurrences are not assertions and are out of its domain, exactly as §12.4 states for the structural-vocabulary proof | `DOCUMENT_CHECK` |
```

**Exact `V-18` token list (six tokens):** `od_1_reading`, `baseline_policy`, `supersession_permitted`,
`generation_applicability`, `scope`, `STANDING`.
**Declared domain:** "every declared field of `§7.2`, `§7.3`, `§7.4`, `§12` and every declared schema in
this document", plus "branch selector … or supersession machinery … in `TABLE-EDGES`, `TABLE-PREDICATES`,
`§6` or `TABLE-CODES`".

(a) **The token set contains no retention-selector class.** `retention_mode` is neither named nor typed any
of the six tokens. Nor does the `scope` token reach a compound such as `retention_scope`: `V-18` requires a
field to be "named or typed `scope`", and `retention_scope` is neither named `scope` nor typed `scope`.
→ `V-18`'s first clause **passes** a `retention_mode` field.

(b) **The second clause does not rescue it.** `V-18`'s machinery clause is domain-restricted to
`TABLE-EDGES`, `TABLE-PREDICATES`, `§6` and `TABLE-CODES` — none of which is an artifact field surface —
and its subject is the **branch** selector, which this document defines as the removed `OD-1(a)`/`OD-1(b)`
security branch (`I-6`, line 436: "**I-6** **no branch selector** (this revision has no producer- or
owner-selectable security branch and no supersession machinery)"; `§2.2` line 121; `§2.2` line 123). A
`P20` retention-mode selector is not a branch selector and does not live in those four surfaces.
→ The second clause also does not fire on a `retention_mode` field.

**Verdict: the attribution `V-18` is false as the frozen bytes stand.** `V-18` is *incomplete* for the
anti-selector rule, not wrong about the rule it does state.

### 1.5 A refuted rescue hypothesis (independent falsification, not inherited)

`CV1`'s revision-5 finding `F-CV1-E` speculated that the `V-18` part of the `§9.5` claim "rests on its
secondary 'no branch selector' clause rather than on a named token". **I refute that.** The secondary
clause is (i) domain-limited to `TABLE-EDGES`, `TABLE-PREDICATES`, `§6` and `TABLE-CODES`, none of which is
a declared field surface, and (ii) about the `OD-1` security **branch** only, per `I-6` and `§2.2`. A
retention-mode selector triggers neither limb. So the `§9.5` sentence has **no working instrument on any of
its three citations**, which is the stronger conclusion.

### 1.6 Provenance of the false sentence (honest disclosure)

The sentence is **not** host prose: it is a revision-5 remediation text. The Mode B block that became
frozen `§9.5` appears, near word-for-word, in
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RB-retention-semantics-fv2b1.md`
(the `FV2-B1` retention-semantics lane), lines 735–737, which asserts the same three citations. It was then
frozen at spec line 745. This is disclosed so the parent does not re-inherit the sentence from the lane
memo during revision-6 remediation.

**Already independently recorded at this base (I agree, with one correction).** The same defect is
`CV4`'s `BLK-3` / `F-4` and the closeout's `CV4-BLK-3` ("CONFIRMED as a narrow false attribution"); `CV1`'s
`F-CV1-E` recorded it but downgraded it to non-blocking, which `CV4` did not. My lane **reproduces** the
finding from bytes and sides with `CV4` on the substance (no named instrument would detect a violation),
while refuting `CV1`'s rescue hypothesis for the `V-18` limb (§1.5).

---

## 2. Schema-surface inventory — what `V-18`'s "every declared field" domain must inspect

`V-18`'s declared domain is *every declared field of `§7.2`, `§7.3`, `§7.4`, `§12` and every declared
schema in this document*. That second phrase pulls in **every field/column/key enumeration in the
document**, not just the four sections named first. The complete inventory, with the bad-actor
retention-selector shape on each surface:

| # | Declared surface (lines) | What declares fields | A bad-actor retention-mode selector on this surface |
|---|---|---|---|
| 1 | `§7.2` verifier-derived authority tuple (462–468) | 5 terms, each row carrying a `Source of truth` and a `Producer may` cell | a 6th term `retention_mode` with `Source of truth = producer declaration` and `Producer may = declare`; or a term whose source is `S3` instead of repository authority |
| 2 | `§7.2` design-record reference tuple (472) | `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)` | a 7th tuple member `retention_mode` |
| 3 | `§7.3` `S3` echo set (477–482) | enumerated echo keys + "the producer authors only `argv`, the declared output root and token, and `execution_mode`" | adding `retention_mode` (or `retention_mode_echo`) to `S3`'s echo set or to the producer-authored set |
| 4 | `§7.4` producer-authored values (486–490) | `argv`; declared output root + provenance token; `execution_mode`; "None of them selects a security policy" | adding `retention_mode` to "the only producer-authored values", i.e. declaring that it selects a retention policy |
| 5 | `§8.2` `identity.json` field enumeration (517–523) | CodeDirectory identity class, `codeLimit`, page size, slot digests, elided-blob digests, bundle identifier, generation's verifier-derived authority tuple, `B`'s parent commit SHA (`S7`), projection path list | **the most natural home:** a top-level `retention_mode`, or a per-digest `retention_mode` attribute beside each elided-blob digest |
| 6 | `§8.3` row 8 (538) | "a canonical, deterministic manifest whose field set **is** the enumeration of `§8.2` (that enumeration is the authority)" | extending the `§8.2` enumeration; row 8 would then *authorize* the field as part of the lawful manifest |
| 7 | `§8.3` retained-member list rows 1–8 (529–540) + projection path convention (558–562) | 8 byte-exact members, one declared deterministic file name each; a member→bundle-path map inside `identity.json` | a 9th retained member `retention_mode.json`, or a map entry that maps each member to a mode |
| 8 | `§8.5` `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` (621–623) | `sha256(CodeDirectory)` + `codeLimit` + page size + code-slot and special-slot digest sets | adding `retention_mode` to the declared identity components |
| 9 | `§8.6` `S9` identity layers (632–643) | two declared layers; CMS blob digest declared "retain-only seal-time measurement" | declaring the CMS digest's class by a named producer-visible field rather than by the verifier's class table |
| 10 | `§8.7` two-class table + `MEASUREMENT_ONLY_DIGEST_KEYS` membership (652–664) | exactly two classes: `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES`, `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`; membership of the measurement-only class | a third class `RETAINED_PRODUCER_DECLARED`, or a member entry carrying `retention_mode` |
| 11 | `§9.4` reference classes (704–709) + arms (a)–(d) (711–718) | exactly four class tags: `PATH_REFERENCE`, `FILE_BLOB_REFERENCE`, `COMMIT_OBJECT_REFERENCE`, `AUTHORITY_DESIGN_RECORD_REFERENCE`; a fifth class explicitly denied ("no fifth reference class exists", 767) | a 5th tag `RETENTION_MODE_REFERENCE`, or an arm (e) resolving a declared mode |
| 12 | `§9.5` `MEASUREMENT_ONLY_DIGEST_KEYS` (740–747) | a closed, verifier-derived, exhaustive **constant**, "**not** a field of any artifact" | promoting the constant into an artifact-carried field (e.g. `identity.json:measurement_only_keys`, or an `S3` echo) |
| 13 | `§9.7` declared constants (794–806) | `PERMITTED_ENTITLEMENT_KEYS` (3 members), `PROHIBITED_ENTITLEMENT_KEYS` (4 members) | adding `retention_mode` to the permitted key set, or declaring a third constant such as `RETENTION_MODE_KEYS` / `RETENTION_EXEMPTION_KEYS` |
| 14 | `§10.1` runtime policy-decision field enumeration (825–828) | "policy decision id, authority, decision time, expiry, named source revisions and occurrence contexts, sensitivity/consent state, purpose, allowed artifact types, processing boundary, approval reference, **retention rule**, egress manifest digest and limits, and `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`" | **consuming the already-listed `retention rule` field of the separate policy-decision artifact as the `P20` mode selector.** Today only the prose "no field in this design may be consumed as one" guards it, and **no instrument tests that guard** |
| 15 | `§11` byte-discipline table (895–903) | 7 relations, each `Lawful form` / `Forbidden substitution` | a row "declared retention mode vs verifier-derived mode | parsed equality", which legalizes the declaration channel instead of deriving the mode |
| 16 | `§12.1` admission rule (911–914) | four admission categories (1)–(4) | a 5th category "(5) selects a retention mode" |
| 17 | `§12.2` `S1` closed render-input field set (918–928) | 8 named read roots, 2 dependency-root lists, `roots.output`; "That is the complete set of discovery-document keys the renderer consumes — three groups and nothing else" | `roots.retention_mode` added to the renderer-consumed key set (renderer selects the mode) |
| 18 | `§12.4` signing-identity field-class table (956–966) | 8 field classes, each with a `Retention` cell and a declared consumer | a row `retention mode / class / exemption | retained in the seal's identity.json (consumed by P20)` |
| 19 | `§12.4` normative privacy rule list (968–994) | 8 numbered prohibitions; `P13`'s stated scan domain | extending `P13`'s declared domain to exclude a new retention field from the privacy scan |
| 20 | `§12.5`/`§12.6` retention statements (1026–1052) | the enumeration of what is not retained; `MEASUREMENT_ONLY_DIGEST_KEYS` reference | a sentence naming a `retention_mode` field as the reason a value is lawfully unretained |
| 21 | `§3.1` `TABLE-NODES` — **`Identity / digest home`** column (168; cells 170–181) | 12 node rows × 8 columns; column 6 is `Identity / digest home` | appending a `retention mode` term to the identity/digest-home cell of `S8`, `S9`, `S11`, `S12` or `S10` — the nodes `P20` actually ranges over |
| 22 | `§3.1` `TABLE-NODES` — `Named consumer(s)` column (168–181) | declared consumer lists | not a mode home; relevant only because `V-12` ranges over it (why `V-12` cannot be the anti-selector instrument) |
| 23 | `§4.1` `TABLE-STAGES` (240–250) + `§4.2` sub-stage table, incl. `N6a`/`N6b`/`N6c` permitted-record sets (259–265) | stage rows; per-sub-stage `may record` / `must not record` field sets | adding `retention_mode` to `N6c`'s permitted-record set beside each member blob id (`S10` is the only post-`B` identity home) |
| 24 | `§4.4` `TABLE-EDGES` (299–328) | 7 columns incl. `EDGE_TYPE` and `CHECK` | a new `EDGE_TYPE` `SELECTS_RETENTION_MODE`, or a `CHECK` value derived from a declared mode |
| 25 | `§4.5` `TABLE-NONEDGES` (341–345) | `X`, `Y`, `RANK`, `INDEPENDENCE_BASIS` | an `INDEPENDENCE_BASIS` cell asserting a retention mode |
| 26 | `§5.2` `TABLE-PREDICATES` (379–409) | `#`, `Predicate`, `Stage`, `Class`, `Failure code` | a **new predicate** reading a mode field — **count-changing** (`§3.3` predicate echo 29→30, new `§13.1` code for the `V-7` bijection, new `§14.2` gate row for `P23` coverage). This is exactly why the extension must ride `V-18` and not a new predicate |
| 27 | `§8.4` `S8` binding model (570–614) | `S8` identity classes, the two-part binding, the optional transformation's `NON_LOAD_BEARING` classification | declaring the transformation's output class by a producer field |
| 28 | `§13.1` `TABLE-CODES` (1080–1110) | `Code`, `One semantic condition`, `Evaluated at`, `Reachable because`, `Resulting branch` | a `Resulting branch` value keyed on a declared retention mode |
| 29 | `§14.2` `TABLE-TIER1-GATE` (1172–1194) | `#`, `Prerequisite`, `Machine check`, `Expected`, `Exists today` | a gate row whose machine check reads a producer-declared mode field |
| 30 | `§15` `TABLE-VERIFICATION-CHECKS` (1262–1284) | `#`, `Check`, `Method`, `Expected`, `Class` | **the present defect itself:** `V-18`'s `Expected` cell is token-scoped, so the anti-selector property is asserted with an instrument that cannot produce its own expected result |
| 31 | `§16.2` closure-domain table (1333–1336) | `Domain`, `Definition`, `Members`, `Normalization key`, `Disposition duty` | a `Disposition` value naming a declared retention mode |
| 32 | `§17` table directory (1363–1372) | 8 stable table ids | a new stable id `TABLE-RETENTION-MODES` declared editorially as a closure surface |

**Mechanical zero-hit check on the canonical selector names (frozen blob):**

```
$ for t in retention_mode retention_class retention_exemption measurement_only_mode \
           evidence_retention_class retention_selector retain_mode; do
    printf '%-28s ' "$t"; grep -c -- "$t" <spec>; done
retention_mode               0
retention_class              0
retention_exemption          0
measurement_only_mode        0
evidence_retention_class     0
retention_selector           0
retain_mode                  0
```

The spec contains **no** declared retention-selector field today — consistent with the rule being
asserted. The defect is that **nothing prevents one being added**, because none of the three cited
instruments ranges over "does this field select a verifier-derived value".

---

## 3. Count-neutral `V-18` extension — exact text

### 3.1 Provenance of every element of the proposal

- `V-18` remains **exactly one `V`-row**. No new `V`-row, no new predicate id, no new failure code.
- The **governing requirement is schema semantics**: each declared field's *declared purpose* (name,
  declared type, declared value source, declared consumer) is read and tested against the document's own
  declaration that `P20`'s mode assignment is verifier-derived. The canonical names are listed **only** as
  a deterministic scanning aid for reviewer/implementer tooling, and the text states explicitly that string
  matching alone is **not** the definition.
- Class **(A)** preserves `V-18`'s existing token list and branch/supersession machinery clause
  **verbatim**, so the existing `B1`/branch-selector purpose is not weakened.
- Class **(B)** carries the no-producer-selected-retention rule. It is **orthogonal** to `V-12`: `V-12`
  asks whether a declared field is *consumed*; `V-18(B)` asks whether a declared field *selects*. A field
  can satisfy `V-12` and fail `V-18(B)` — which is exactly the `retention_mode`-consumed-by-`P20` case.
  `V-12` is therefore **not edited**.

### 3.2 Proposed replacement row for `TABLE-VERIFICATION-CHECKS` `V-18`

```markdown
| V-18 | **Verifier-derived security truth is not producer-selectable — security-branch selectors and retention-mode selectors** | **Governing requirement (schema semantics; the listed names are a deterministic scanning aid, not the definition).** For every declared field, column, key or enumerated constant on every declared field surface of this document — `§7.2`, `§7.3`, `§7.4`, `§12` in all its subsections, and every declared schema in this document (`TABLE-NODES` `§3.1`, `§4.1`/`§4.2`, `TABLE-EDGES` `§4.4`, `TABLE-NONEDGES` `§4.5`, `TABLE-PREDICATES` `§5.2`, `§8.2`/`§8.3`, `§8.4`, `§8.5`, `§8.6`, `§8.7`, `§9.4`, `§9.5`, `§9.7`, `§10.1`, `§11`, `TABLE-CODES` `§13.1`, `TABLE-TIER1-GATE` `§14.2`, `TABLE-VERIFICATION-CHECKS` `§15`, `§16.2`, `§17`) — read the field's **declared purpose** (its declared name, declared type, declared value source and declared consumer) and require that no declared field's purpose is to select, propose, declare, override or exempt a value that this document declares verifier-derived. A field is a forbidden selector when its **declared purpose** is to choose such a value, **whether or not** its name contains any listed token; a field with an unlisted name whose declared purpose has that effect fails this check. **(A) Security-branch selectors — existing semantics preserved.** No field is named or typed `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or `STANDING`; and no branch selector and no supersession machinery exists in `TABLE-EDGES`, `TABLE-PREDICATES`, `§6` or `TABLE-CODES`. **(B) Retention-mode selectors — the no-producer-selected-retention rule.** `P20`'s retention-mode assignment is declared by this document to be derived by the **verifier** (`§9.5`) and is never producer-selected, so no declared field may select, propose, declare or exempt a `P20` retention mode or class for any recorded value. Canonical forbidden selector names and stems, listed **for deterministic scanning only**: `retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`, `evidence_retention_class`. This clause additionally fails closed on: a field under any other name whose declared purpose is the same; a promotion of the verifier-derived constant `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact-carried, producer-supplied or policy-supplied field; and consumption of the runtime policy decision's `retention rule` field of `§10.1` as a `P20` mode. This clause does not overlap `V-12`: `V-12` asks whether a declared field is **consumed**, while `V-18(B)` asks whether a declared field **selects**, so a field may satisfy `V-12` and fail `V-18(B)`, and `V-12` is deliberately left unedited | **zero selector fields and zero selector-bearing machinery instances.** Producible by the schema-semantics test above. The (A) and (B) name lists each contribute a mechanical zero-hit scan whose result is **necessary but not sufficient**; no claim is made that string matching alone defines the prohibition. The instrument remains **field-scoped, not text-scoped**: a listed token may occur as an ordinary prose word, and such an occurrence is not an assertion and is outside the domain, exactly as `§12.4` states for the structural-vocabulary proof | `DOCUMENT_CHECK` |
```

### 3.3 Count-neutrality — checked, and it is neutral

Mechanical evidence from the frozen blob:

```
$ sed -n '1262,1284p' <spec> | grep -cE '^\| V-[0-9]+ \|'
21
$ sed -n '1262,1284p' <spec> | grep -oE '^\| V-[0-9]+' | tr -d '| '
V-1 V-2 V-3 V-4 V-5 V-6 V-7 V-8 V-9 V-10 V-11 V-12 V-13 V-14 V-15 V-16 V-17 V-18 V-19 V-20 V-21
$ sed -n '379,409p' <spec>   | grep -cE '^\| \*\*P[0-9]'      # predicates
29
$ sed -n '1082,1110p' <spec> | grep -c '^| `'                 # TABLE-CODES rows
29
$ sed -n '1174,1194p' <spec> | grep -cE '^\| [0-9]+ \|'        # TABLE-TIER1-GATE rows
21
$ grep -nE "V-18([^0-9]|$)" <spec>
745:   carries a retention-mode, class or exemption field; such a field would violate `I-12`, `V-12` and `V-18`.
1281:| V-18 | **B1 unconditional in this revision** | ...
$ sed -n '1172,1194p' <spec> | grep -oE "V-[0-9]+" | sort -u     # gate rows naming a V-row
(no output — zero)
$ sed -n '1293p' <spec>
**that table by identity**, and every count-bearing row (`V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`,
```

| Count / closure surface | Declared | Re-deriving instrument | Effect of the extension |
|---|---|---|---|
| `§3.3` Verification checks | **21** (`V-1`…`V-21`) | `V-13` | **none** — `V-18` stays one row; the row count re-counts to 21 |
| `§3.3` Predicates | **29** | `V-8` | **none** — no predicate added |
| `§3.3` Distinct failure codes | **29** | `V-11` | **none** — no code added |
| `§3.3` Tier-1 gate rows | **21** | `V-14` | **none** — `V-18` is a `DOCUMENT_CHECK`, and no gate row names any `V`-row |
| `V-7` predicate↔code bijection | exactly one each way | `V-7` | **none** — predicate set and code set are byte-unchanged |
| `V-10` / `P23` predicate coverage | zero unguarded | `V-10`, `P23` | **none** — `V-18` is not a predicate and is outside `P23`'s domain |
| `§15` count-bearing-row list (line 1293) | `V-1,V-2,V-3,V-4,V-6,V-8,V-11,V-13,V-14,V-15` | — | **none** — `V-18` is not in the list |
| `§3.3` load-bearing tables | **8** | `V-15` | **none** — `V-18` is not a table |

Additional checks: `V-18` is named on **exactly two lines** of the frozen blob (745, 1281), so changing its
`Check`/`Method`/`Expected` cells breaks **no** cross-reference. `V-18`'s current internal title
("B1 unconditional in this revision") is **cited nowhere else**; the generalized title in §3.2 is a
textual change *within the one row*, not a new row. If the governing rule forbids retitling a frozen row,
the same row may keep its old title with `(A)`/`(B)` appended — but a row titled "B1 unconditional" that
also tests `P20` would misdescribe itself, so the generalized title is the honest form. This is the
parent's call and is count-neutral either way.

### 3.4 Why no new `V`-row, predicate or code is required (proof of feasibility)

1. **The runtime semantics already exist and are already instrumented.** `P20` (`§5.2`) is a
   `MACHINE_REQUIRES_TIER1` predicate whose text already declares "No artifact field, label or narrative
   selects a mode", whose failure code `EVIDENCE_NOT_RETAINED` already exists in `TABLE-CODES`, and whose
   capability is already named by `TABLE-TIER1-GATE` row 16 (which assigns every recorded value and
   verifies Mode B's three conditions). Nothing about the runtime prohibition needs a new predicate.
2. **The document-side instrument slot already exists.** `V-18` is a `DOCUMENT_CHECK` whose declared job is
   to inspect **every declared field … and every declared schema in this document** for a prohibited field
   class. That is precisely the shape required. It is missing one *class* (`(B)`), not a whole instrument.
3. **A new predicate would be strictly worse.** Adding one would force `§3.3` predicates 29→30, a new
   `§13.1` code to keep `V-7`'s bijection, and a new `§14.2` row to satisfy `P23`'s coverage — a
   four-count cascade plus a new Tier-1 gate row, for a property the document already states normatively
   and for a *document-consistency* duty that `TABLE-PREDICATES` rows cannot perform (`§5.1`: predicates
   are machine/tier classes; `DOCUMENT_CHECK` rows are "a different subject surface and are not
   predicates", line 374–375).
4. Therefore **no new `V`-row, no new predicate id, and no new failure code is required**, and the
   repository bytes contain no evidence to the contrary.

---

## 4. Honest replacement prose for `§9.5`

### 4.1 Exact bytes replaced (lines 744–745)

```
   authority for its own membership. It is **not** a field of any artifact, and no artifact of this design
   carries a retention-mode, class or exemption field; such a field would violate `I-12`, `V-12` and `V-18`.
```

The two preceding sentences of condition 1 (lines 741–744, through "That constant is the sole authority for
its own membership.") are **unchanged**. The replacement begins at "It is **not** a field of any artifact"
and is written to sit inside the numbered condition-1 paragraph at the same indentation:

```markdown
   It is **not** a field of any artifact, and no artifact of this design carries a retention-mode, class or
   exemption field. The three instruments this rule was formerly attributed to do not carry it, and they
   are not interchangeable: `I-12` is the **no-unbound-normative-field** rule and is satisfied by any
   declared field that is consumed, so a `retention_mode` field consumed by `P20` would satisfy it; `V-12`
   is the **consumer-closure** instrument over the declared field surfaces and is likewise satisfied by
   such a field; neither instrument asks whether a field **selects** a value. `I-12` and `V-12` therefore
   keep exactly their existing purposes, unchanged. The **selector prohibition** — no declared field may
   select, propose, declare or exempt a retention mode — is carried by `V-18`'s retention-mode selector
   class, a schema-semantics instrument over the declared field surfaces. The **runtime semantics** are
   `P20`'s: the mode is `DERIVED_BY_THE_VERIFIER` as the total function declared in the paragraph above,
   and it is `NEVER_PRODUCER_SELECTED`.
```

Why this form:

- It **removes** the false `I-12`/`V-12`/`V-18` attribution and states, in the same breath, *why* each of
  `I-12` and `V-12` would be satisfied (so a future reader cannot re-derive the false claim).
- It keeps `I-12`'s and `V-12`'s purposes intact and untouched.
- It places the **selector prohibition** on `V-18` and the **runtime semantics** on `P20`, which is the true
  relation.
- It points back to the paragraph above (lines 722–727) for the total-function statement instead of
  restating it, honouring `§3.3`'s "one authoritative home / do not restate a derivable value" rule.
- It introduces **no** count, no table row, no predicate and no code — `§9.5` is prose.

### 4.2 Other sites in the document that attribute the anti-selector rule to `I-12`, `V-12` or `V-18`

**Exhaustive grep result over the frozen blob (the WHOLE document):**

```
$ grep -n "I-12" <spec>
53:| 5 | The revision-2 `generation_applicability` field had no consuming predicate (`I-12` false) | ...
441:(§11); **I-11** evidence minimization (§12.1); **I-12** no unbound normative field (every field of every
745:   carries a retention-mode, class or exemption field; such a field would violate `I-12`, `V-12` and `V-18`.
$ grep -nE "V-12([^0-9]|$)" <spec>
745:   ... such a field would violate `I-12`, `V-12` and `V-18`.
1275:| V-12 | **Reachability and consumer closure** | ...
$ grep -nE "V-18([^0-9]|$)" <spec>
745:   ... such a field would violate `I-12`, `V-12` and `V-18`.
1281:| V-18 | **B1 unconditional in this revision** | ...
```

**Result: exactly one normative site in the document makes the false attribution — line 745**, and it is
the sentence replaced in §4.1. Every other occurrence is either the instrument's own definition (lines 441,
1275, 1281) or a *correct* use of `I-12` (line 53, the unbound-field case). There is **no second
spec-internal site** requiring a truthful rewrite.

The following spec-internal sites are **not false** and need no rewrite, but they are adjacent and were
checked so the parent does not over-correct:

| Site | Why it needs no rewrite |
|---|---|
| `I-12` definition (441–442) | Correct: it is a boundness rule. Do **not** "strengthen" it into an anti-selector rule; that would falsify it against line 53's own example. |
| `V-12` (1275) | Correct for its stated purpose. Leave unedited; the fix is to stop citing it as an anti-selector instrument. |
| `V-18` (1281) | Not false, but **incomplete** for this rule — that is what §3.2's extension repairs. Rewriting it *is* the fix, not the defect. |
| `§2.2` item 3 (123–124) and `§12.4` structural-vocabulary proof item 1 (1013–1015) | Both declare class (A) only (`scope`/`STANDING`/the six tokens). They are true statements about the `GENERATION_SCOPED_ONLY` property. **Observation, not a defect:** `§12.4`'s proof enumerates its domain as "`§7.2`, `§7.3`, `§7.4`, `§9.7` or `§12`", which is *narrower* than `V-18`'s "every declared schema in this document". Optional consistency alignment for a future revision; no false claim either way. |
| `§10.5` "must never be written" list (886–889) | Does not contain the anti-selector sentence. Optional: a future revision could add the retired false attribution to this list so it cannot be reintroduced. |

### 4.3 Other in-repository occurrences — disclosed, not rewritten (frozen evidence)

Repo-wide grep (`grep -rn "would violate" docs/ | grep -E "I-12|V-12|V-18"`) returns, besides spec line 745:

| Artifact | Classification | Truthful action |
|---|---|---|
| `…-spec-revision5/certification-closeout.md:143` | Records the sentence as `CONFIRMED as a narrow false attribution` — a **truthful** record. | none (preserve) |
| `…-revision5/lanes/CV4-complete-adversarial-review.md:284, 367–372, 492–494` | Records it as `F-4` / `BLK-3`, correctly false. | none (preserve) |
| `…-revision5/lanes/CV1-graph-predicate-gate-regression.md:386` | `F-CV1-E`, non-blocking; its `V-18` rescue hypothesis is **refuted in §1.5 above**. | preserve; do not cite as authority for the "secondary clause" rescue |
| `…-revision5/lanes/CV2-retention-s8-s9-privacy.md:215` | **Repeats the false sentence as a true defense** ("Producer-selectability. There is none."). | preserve as history; **must not be re-inherited** by the revision-6 writer as authority |
| `…-revision5/lanes/RB-retention-semantics-fv2b1.md:677–678, 735–737` | The **origin** of the false attribution; also cites **stale** line numbers (441/1208/1214, whereas in the frozen blob `V-12` = 1275 and `V-18` = 1281). | preserve as history; **must not be copied** forward |

Per this repository's evidence discipline (history is preserved, not rewritten; corrections are forward),
these prior memos are **disclosed and superseded**, not edited. Only the spec site (§4.1) and the `V-18`
row (§3.2) are proposed for change.

---

## 5. Envelope

```
RC6_VERDICT = REPRODUCED
FALSE_ATTRIBUTIONS = I-12,V-12,V-18
V18_EXTENSION_COUNT_NEUTRAL = YES
NEW_V_ROW_REQUIRED = NO
EFFECTIVE_MODEL = NOT_OBSERVED
```

**Envelope notes.**

- `RC6_VERDICT = REPRODUCED`: all three attributions were re-derived from base-blob bytes and each is
  false; the anti-selector rule as written has **no working instrument** on any of its three citations.
  This reproduces (and agrees with) the pre-existing `CV4-BLK-3` / `F-4` record at this base, while
  **refuting** `CV1`'s `F-CV1-E` rescue hypothesis for the `V-18` limb (§1.5).
- `FALSE_ATTRIBUTIONS = I-12,V-12,V-18`: every one of the three is false. None is true, fully or partly.
- `V18_EXTENSION_COUNT_NEUTRAL = YES`: `V-18` remains one `V`-row; `§3.3`'s verification-check echo stays
  21, predicates stay 29, codes stay 29, gate rows stay 21; the `V-7` bijection is untouched; no gate row
  names `V-18` or any `V`-row.
- `NEW_V_ROW_REQUIRED = NO`: the runtime rule already lives in `P20` + `EVIDENCE_NOT_RETAINED` + gate row
  16, and the document-side duty fits `V-18`'s existing declared domain; no repository evidence proves a
  new row/predicate/code necessary (§3.4).
- `EFFECTIVE_MODEL = NOT_OBSERVED`: no observable runtime model or reasoning metadata was surfaced by the
  session environment (`DSH_*` exposes only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`) or by
  the local DSH store (no model/reasoning key in `settings.yaml`; no session record for this session id).
  The **contract-declared** value is `deepseek-flash` / reasoning `high`; per the repository's
  "verify-or-block" rule for effective model/reasoning, this lane reports `NOT_OBSERVED` rather than
  asserting the declared value as verified.

---

## 6. Handoff

- **Status:** complete, `REVIEW_ONLY`, no blocker.
- **Deliverable:** this memo only — `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RC6-anti-selector-instrument.md`.
- **Changed paths:** none other than this memo. No spec/authority/runtime file touched; main checkout
  untouched; nothing pushed.
- **Actionable for the parent:** (1) replace spec lines 744–745 with §4.1's text; (2) replace the `V-18` row
  (line 1281) with §3.2's text; (3) do **not** strengthen `I-12` or `V-12`; (4) do **not** carry RB's or
  CV2's copies of the false sentence into revision 6. No count, no `TABLE-EDGES`, no `TABLE-PREDICATES`, no
  `TABLE-TIER1-GATE` row and no predicate↔code bijection changes.
