# R4 — privacy / minimality / historical-finding-completeness review

Lane `R4`, REVIEW_ONLY: privacy model, renderer-consumed field set, spec privacy scan, raw-discovery
retention, `OD-C1`, historical mapping, minimality/YAGNI. Read-only; no executable was run.

## 0. Preflight

| Item | Value |
|---|---|
| Repo root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch | `controller/gate0/portfolio-v1` (unchanged) |
| HEAD | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` |
| `git status --porcelain` | `?? .agents/` · `?? .stage-b-build/` · `?? docs/gate0/runs/` · `?? docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` · `?? macos/stage_b/.build/` |
| Spec `git hash-object` | `1ac1cf5e3f6562c025f35d71713389154d96678d` |
| Spec `shasum -a 256` | `58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a` |
| Spec line count (`wc -l`) | **663** |

Historical memos/review and the raw discovery were read only as source-of-truth cross-checks (key names
and boolean predicates only — no personal value transcribed).

## 1. Renderer-consumed field set

Independent measurement of the only renderer in `scripts/`:

```
$ grep -n 'roots\|_roots\|d\.get\|discovery' scripts/stage-b-render-entitlements.py
14:  roots=discovery.get("roots",{})
15:  read=[roots.get(k) for k in ("worktree","worktree_src","python","python_runtime","model","synthetic","ffmpeg","ffprobe")]
16:  read.extend(discovery.get("tool_dependency_roots", []))
17:  read.extend(discovery.get("python_dependency_roots", []))
24:  ... root=a.output_root or d.get("roots",{}).get("output")
$ grep -n 'signing' scripts/stage-b-render-entitlements.py
(no match, exit 1)
```

Renderer-consumed discovery keys, exhaustively: `roots.worktree`, `roots.worktree_src`, `roots.python`,
`roots.python_runtime`, `roots.model`, `roots.synthetic`, `roots.ffmpeg`, `roots.ffprobe` (L15, in that
order), `tool_dependency_roots` (L16), `python_dependency_roots` (L17), and `roots.output` (L24, read
**only** when `--output-root` is absent; the CLI value wins). `signing`, `tools`, `schema_version` and
`status` are never read. **The renderer reads nothing from `signing`.**

Match against §10.2 (L463–466): **MATCH on substance, one addition, one naming gap.**

- Read-roots group: exact match (8 keys, same order).
- Dependency-roots group: exact match (2 keys).
- Read-write root row ("the effective output root | resolved with the renderer's write-root rule"):
  semantics covered, but the key `roots.output` and the `--output-root` precedence (L24) are not stated
  (non-blocking, §8/N4).
- Diagnostic row: **a field the renderer does not consume is added to `S1`** — this contradicts the
  paragraph it sits under and is blocker B1.

## 2. Privacy scan of the specification

```
$ grep -nEi '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|team[ _-]?id|common name|\bCN\b|BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]|ghp_|AKIA|/Users/|yusuf|Apple Development|DESIGNATED REQUIREMENT|leaf CN' docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
479:- Fields such as a signing leaf common name or an email address are **not** retained merely because a
505:| `SIGNING_IDENTITY_DRIFT` | leaf CN / team / bundle id / designated-requirement form differ from `S4` | `N4` |
```

Two hits, both **field-class names, no values**. A stricter literal scan (`python3`, regex over the same
file) returned: emails 0, PEM/private-key 0, API-key shapes 0, `/Users/...` paths 0; `hex40` 6 = the six
commit/blob SHAs of §1.1/§3.1; `hex64` 2 = the two blob sha256s of §1.1/§6. Cross-check against the raw
discovery without reproducing it: `signing.common_name` contains `"@"` = True, starts with
`Apple Development` = True, its literal is **not** in the spec (False), none of its >6-char tokens are in
the spec, and `signing.sha1` is not in the spec. **The specification contains no personal or protected
value and does not reproduce the raw discovery's personal field values.** §6's sentence "no protected or
private value appears anywhere in this specification" (L267–268) is confirmed by measurement.

## 3. Raw-discovery retention analysis

§10.3 (L473–477) is explicit and correct in intent: raw `host-discovery.json` "is **NOT** a tracked
Generation-B evidence artifact and is **NOT** required as byte-exact package content", may be
"ephemeral/local diagnostic evidence", and Generation B "MUST consume the frozen `S1` directly". §7.4
(L316–317) also excludes `.stage-b-build/` as an evidence home, and `git check-ignore -v
.stage-b-build/host-discovery.json` → exit 1 (not ignored; untracked today).

**A remaining retention path exists, and it is the only one: `S1`'s own diagnostic field.** §10.2 L466
records "a digest of the raw discovery bytes that produced this projection | recorded as **diagnostic
evidence only**". Three rules then disagree about it:

1. §10.2 L459: "`S1` contains **only** the renderer-effective values" — false, this field is not
   renderer-effective (the renderer never reads it; L14–L24).
2. §7.4 L316: "Every digest recorded in `S5`…`S12` must resolve to a retained path." Read literally the
   range starts at `S5`, so `S1` escapes; read as "every recorded digest" it forces retention of the raw
   discovery — exactly what §10.3 forbids.
3. `P11` (L261) has no range: "Every reference any artifact declares resolves either to a path in `S13`'s
   tree, or to an external owner artifact". A digest of non-retained bytes is either an unresolvable
   reference (`EVIDENCE_REFERENCE_UNRESOLVED` on an honest run) or not a "reference" — and the spec never
   defines the term.

There is also no key name, no digest algorithm and no encoding for this field, and no predicate consumes
it (`P1`–`P13` never mention it). So it is simultaneously an extra field in a set declared closed, a
tracked fingerprint of bytes that embed a personal email, and a rule conflict. See B1.

## 4. `OD-C1` resolution check

Read `LANE-C …lifecycle.md` §10 (L583–619, proposed `OD-C1`, three owner options, "I recommend nothing
here") and the review §8.5 (L536–557, "The parent takes no decision; `OD-C1` is added to the owner's
queue").

Spec: §1.3 L48–49 "`OD-C1` is resolved **at the architectural policy level only** (§10), which is not an
owner decision"; §6 L265–268 discharge paragraph; §10.3 L482–483 records the finding **by reference**
only. No personal value is copied (§2 above). No sentence claims "this decides `OD-C1`". **No overclaim of
owner authority; no underclaim of the residual** — this part is honest, and §9.5's
`EXTERNAL_TO_GENERATION`/`INDEPENDENTLY_RE_RESOLVABLE` limit is consistent with the reviewed history.

Two qualifications: (a) the spec in fact selects LANE-C's option **C1-b** (deterministic
render-relevant-only projection) as mandatory — defensible as a strictly safer architectural floor, but
it is a choice among the owner's options; (b) the discharge sentence is **not supported by §10 as
written**, because §10.3 L479–481 asserts the signing leaf CN / email "are not consumed by the renderer,
by a governing predicate, or by the build/sign boundary" while §11.1 L505's `SIGNING_IDENTITY_DRIFT`
compares "leaf CN / team / bundle id" against `S4` at `N4`. That is B2: the policy as written does not
exclude the field class `OD-C1` was raised about.

## 5. Historical mapping audit

Source of truth: `LANE-F-findings-matrix.md` (227 rows; §5.1 TOTAL = 227 — spec's "227-row" references in
§1.1/§14 are accurate). §14 references the matrix rather than copying it: confirmed, no finding rows are
reproduced.

| Finding | Spec location | Adequate? | Notes |
|---|---|---|---|
| `RC-A` graph coupling | §14 row; `I-1`; §4.3–§4.5 | YES | Digest-edge ordinal + topological order; `MC-1`/`MB-1`/`RD-7`/`E-33`/`CY-2…CY-6` are real IDs (LANE-A §CY table) |
| `RC-B` mutation-after-freeze | §14 row; `I-3`, `I-4`, `P6`; §3.2 | YES | Review's RC-B also lists `MC-3`(E-ii); spec routes both channels to RC-C — coverage present, membership remapped (N5) |
| `RC-C` producer election | §14 row; `I-5`, `I-10`, `P1`–`P5`; §9 | PARTIAL | `I-5`/`P1`–`P4` are real rules; `I-10` is asserted, not enforced (N3), and `MC-3` is called "Closed" while all enforcement is deferred to §12.2 |
| `RC-D` record asserts completeness | §14 row; §14.1 `MC-4`; `P11`; §13 | PARTIAL | The set-difference rule is stated as prose only; `P11` is artifact reference closure, unrelated; `V-12` is a literal-ID presence check. No `V`-check implements the stated instrument (N2) |
| `RC-E` descriptive-artifact creep | §14 row; §15 | YES | 663 lines ≤ 800 target |
| `MC-1` | §14.1; §3.2 (`A17` dropped); §4.3–§4.4 | YES | Structural: no anchor artifact, `I-1` |
| `MC-2` | §14.1; §3.2; `I-3`/`I-4`/`P6` | YES | No in-anchor manifest, no hybrid path |
| `MC-3` | §14.1; §9; `I-5`/`I-10` | PARTIAL | Externalization+binding rules exist; "Closed" overstates unbuilt §12.2 enforcement; `I-10` counterexamples (N3) |
| `MC-4` | §14.1 | PARTIAL | Cites §11.2/§13/§14.2 as the disposition homes; none contains the instrument (N2) |
| `MC-5` | §14.1; §11.2 | YES | No single-stage invariant is asserted; but `V-9` re-creates a blanket "`I-10` holds | PASS" claim (N3) |
| `N-12` | §14.1 last row; `P12`; §11.1 | **NO** | See B3 |

`MC-1`…`MC-5` each have exactly one explicit row in §14.1. `N-12` has a row, but its claim is false:
§14.1 says "this specification uses exactly one identity term, `generation identity`, and defines no
second colliding code", while `P12` itself says "**Generation identity separation.** Unique generation
identity; namespace reuse fails closed" — i.e. it re-introduces the second concept (`namespace reuse` /
"namespace collision") and defines **no** failure code for it, which is structurally the same defect
matrix §5.3 documented for the historical `GENERATION_IDENTITY_COLLISION` (used at `design:422`/`:1010`,
defined nowhere). The disposition is asserted without a structural rule behind it.

## 6. Minimality audit

- **Length:** 663 lines (`wc -l`) — inside §15's 500–800 target, well under the 900 ceiling. PASS.
- **No embedded apparatus:** 4 fence lines total = 2 short code blocks (topological order L210–222,
  security default L389–393). No certification transcripts, no 227-row matrix, no repeated evidence
  narratives, no owner-decision texts. §14 references the matrix; §1.1 references lanes by path.
- **Node/predicate surface:** 14 nodes vs LANE-E §8.2's 12 minimal nodes; the delta is bookkeeping
  (spec counts the anchor commit `S7` and package commit `S13` as nodes and keeps a post-build
  `S10` manifest; LANE-E counts a pre-build manifest `N10` instead). 13 predicates vs LANE-E's 15.
  Defensible — not inflated.
- **Code surface:** 26 declared codes vs LANE-E §7.3's measured 14-code minimum that preserves every
  accept/reject decision. The 8 `OWNER_RULING_*` codes cover a mechanism LANE-E did not model, so the
  comparison is not exact, but no per-code replacement analysis exists despite §15 L649–650 ("must not
  add a node or a failure code without naming what it replaces"), and §11.1's heading itself says
  "**18 codes**" against 26 rows and §3.4's declared 26 (N1).
- **Removable with no loss of a stated guarantee:** exactly one entity — the `S1` "Diagnostic (non-render)"
  raw-discovery digest (§10.2 L466). It is declared to have no rendering and no predicate consumer, and
  removing it removes B1's retention conflict and the "only renderer-effective values" contradiction at
  zero cost to any guarantee. (The §10.2 write-root row should then name `roots.output` explicitly — N4.)

## 7. BLOCKERS

**B1 — `S1`'s raw-discovery digest defeats §10.3 and makes `S1` unbuildable as a closed set.**
*Quote:* §10.2 L459 "`S1` contains **only** the renderer-effective values"; L466 "a digest of the raw
discovery bytes that produced this projection | recorded as **diagnostic evidence only**"; §7.4 L316
"Every digest recorded in `S5`…`S12` must resolve to a retained path"; `P11` L261 "Every reference any
artifact declares resolves either to a path in `S13`'s tree, or to an external owner artifact".
*Defect:* a non-renderer field is added to a set declared closed; the field has no key name, algorithm or
encoding and no predicate consumer; and §7.4/P11 disagree over whether it must resolve. An implementer
must choose between retaining raw discovery (contradicting §10.3 and `C-3`) and failing
`EVIDENCE_REFERENCE_UNRESOLVED` on an honest run — a second, undocumented interpretation of `S1`.
*Materiality:* it reopens the exact retention path `C-3`/`OD-C1` exist to close, makes §10.2's "only"
claim false, and yields a tracked fingerprint of bytes that embed a personal email.
*Minimal correction:* delete the §10.2 diagnostic row (or, if provenance is required, give it a key name,
`sha256` algorithm and encoding, declare it non-resolving, and exempt it by name in §7.4 and `P11`);
state in §10.3 that no digest of raw discovery bytes appears in any tracked artifact.

**B2 — `SIGNING_IDENTITY_DRIFT` vs §10.3: the privacy model does not exclude the `OD-C1` field class.**
*Quote:* §10.3 L479–481 "Fields such as a signing leaf common name or an email address … are not consumed
by the renderer, by a governing predicate, or by the build/sign boundary"; §11.1 L505
"`SIGNING_IDENTITY_DRIFT` | leaf CN / team / bundle id / designated-requirement form differ from `S4` |
`N4`"; §4.1 `N4` fails closed on it; §3.1 `S4` is anchored and packaged; §6 L265–268 claims the `OD-C1`
question "is resolved **at the architectural policy level** by `I-9` and §10".
*Defect:* the drift check's comparison target is `S4` at `N4`, so a leaf CN (and team identifier) is a
normative field that **is** consumed by a governing condition, and `I-9`'s admission ground 1 admits it
into tracked evidence. §10.3's blanket exclusion sentence is falsified by the spec's own failure model.
Either the historical personal email returns via `S4`, or the code is unevaluable — and
`SIGNING_IDENTITY_DRIFT` has no predicate among `P1`–`P13` (only `P7`, a passthrough, sits at `N4`), so
`I-10` ("Every normative field is consumed by a predicate") is violated either way.
*Materiality:* this is the privacy guarantee (guarantee 9 / `C-3`) and the `OD-C1` discharge; as written
the minimization rule cannot exclude the one field class the historical finding named.
*Minimal correction:* specify `S4`'s signing-identity fields as verifier-derived opaque/derived values
(no human-readable CN/email/team string), add one sentence to §10.2/§10.3 forbidding any human-readable
CN, email or team identifier in any tracked artifact, and name the predicate that evaluates
`SIGNING_IDENTITY_DRIFT`.

**B3 — §14.1's `N-12` disposition is asserted, not structural.**
*Quote:* §14.1 L628 "`N-12` … **Accounted for explicitly.** `P12` defines generation-identity separation
as one concept with one closed condition; this specification uses exactly one identity term, `generation
identity`, and defines no second colliding code"; `P12` L262 "**Generation identity separation.** Unique
generation identity; namespace reuse fails closed".
*Defect:* `P12` introduces "namespace reuse" and "namespace collision" — the second concept — and binds it
to `N2`, but §11.1's closed vocabulary contains no code for it (26 rows, none identity/namespace) and
§4.1's `N2` fails-closed column lists only `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`. A
fail-closed condition with no name is unenforceable and an implementer must invent a code. This is
structurally the historical defect matrix §5.3 documented (`GENERATION_IDENTITY_COLLISION` used at
`design:422`/`:1010`, defined nowhere), so `N-12` is reproduced rather than resolved.
*Materiality:* §14.1 asserts a material finding is accounted for while the code surface leaves its
condition unnamed; §12.2 item 6 makes `P12` a mandatory Tier-1 mechanism, so the gap lands in the
generation gate.
*Minimal correction:* replace `P12`'s wording with the single term already used elsewhere ("unique
generation identity; a reused generation identity fails closed") and add the missing code (e.g.
`GENERATION_IDENTITY_COLLISION`) to §11.1 and to `N2`'s fails-closed column — or drop `P12` and cite the
predicate/code that already carries the condition.

## 8. NON-BLOCKING COMMENTS

1. **`N1` — §11.1's heading undercounts its own table.** "### 11.1 Vocabulary (18 codes, …)" sits above
   26 code rows; §3.4 declares 26 and calls it "count of §11.1 rows". Fix the heading to 26 (this is the
   `C-1` count class the spec claims to have fixed). Also no `V`-check counts codes.
2. **`N2` — `RC-D`/`MC-4` disposition locations are inaccurate.** §14.1 `MC-4` cites "§11.2, §13, §14.2"
   and §14 cites "`P11` + §13's mechanical checks", but §13 contains no set-difference/enumeration
   instrument and `V-12` is a literal-ID presence check — the instrument `LANE-F-N4` classified
   `MATERIAL (method)`/`STILL_APPLICABLE`. The prose rule in §14 is a process rule, not a structural one;
   either add the check or mark `RC-D`/`MC-4` PARTIAL.
3. **`N3` — §13 `V-9` is an `MC-5`-shaped blanket claim.** `V-9` expects "`I-10` holds | PASS", but §9.2
   makes `applicable_spec`, `applicable_plan`, `authority`, `decision_time` and `supersession_permitted`
   required, and no `P1`–`P13` consumes them. Drop them or add consumers; as written `V-9` would record a
   false `PASS` of exactly the class §11.2 disclaims.
4. **`N4` — §10.2's write-root row does not name the field.** The renderer's effective write root is
   `--output-root` else `roots.output` (L24); §10.2 says only "the effective output root". Name
   `roots.output` and the precedence (S3's "output root **and its source**" and
   `OUTPUT_ROOT_AMBIGUOUS` cover the recording, not `S1`'s key set).
5. **`N5` — `MC-3` wording and RC membership.** §14.1 "Closed by externalization plus binding" should read
   "structurally addressed; enforcement pending §12.2"; and the review places `MC-3`(E-ii) in `RC-B`
   whereas §14 routes both channels to `RC-C` — harmless but a deviation from the source class table.
6. **`N6` — land-register consistency.** `.stage-b-build/` is untracked but not ignored
   (`git check-ignore -v` exit 1), so §10.3's "NOT a tracked … artifact" rests on convention plus §7.4;
   consider recording the ignore rule as a Tier-1 item.

## 9. Verdict

**`R4_BLOCKED`** — 3 blockers (B1, B2, B3), all inside this lane's scope and each defeating or materially
weakening a stated guarantee or coverage claim; each carries a minimal correction. The spec's privacy scan
is genuinely clean, §10.3's raw-discovery prohibition is correctly stated in intent, `OD-C1` copies no
personal value and claims no owner decision, and §15's length/reference discipline is met (663 lines).
