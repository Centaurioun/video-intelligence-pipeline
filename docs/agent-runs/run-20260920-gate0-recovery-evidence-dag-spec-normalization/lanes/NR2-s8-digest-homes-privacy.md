# NR2 — `S8` / `S9` / digest homes / privacy — Review Lane Memo

## 0. Header

| Item | Value |
|---|---|
| Lane | `NR2` |
| Frozen base SHA | `7a1f75d92df8e460745134fb5a178f6f07452078` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR2` |
| Subject | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, REVISION 3, blob `7778b5cf57653e9eee1ec102031096c5d9446400`, 1251 lines |
| Mode | `REVIEW_ONLY` |
| Effective model / reasoning (observed) | `deepseek-flash` / `high` |

**`REVIEW_ONLY` statement.** This lane edited exactly one file — this memo. No other
repository file was created, modified, deleted or renamed. The only git write commands run were
`git add` and `git commit` of this one memo on this lane branch. Nothing was pushed. No
subagent/child was spawned. The preserved Stage-B fixture at
`.stage-b-build/StageBSandboxRunner.app` was read **read-only**; it was not built, signed,
mutated, or passed to `codesign`.

**Subject identity, re-derived.** `git hash-object` = `7778b5cf57653e9eee1ec102031096c5d9446400`;
`wc -l` = `1251`; `wc -c` = `115475`.

**Effective model/reasoning, observed.** `<user-home>/.dsh/settings.yaml` declares
`agent-default-model: model: deepseek-flash, reasoningEffort: high`; the decompressed session log
for `$DSH_SESSION_ID` contains `"model":"deepseek-flash"` (×9) and `"reasoningEffort":"high"` (×1).
No `off`/`low`/`max` value was observed.

---

## 1. Ordered findings

### NR2-1 — `MB-D`: the team-identifier clause in §12.4 is an absolute claim falsified by the design's own retention

* **ID:** NR2-1
* **DEFECT:** The `§12.4` field-class table's last row asserts an **absolute** privacy property —
  no team-identifier value in **any** tracked artifact — while the same section, three lines later,
  discloses that the team identifier is **structurally embedded** inside the retained
  `CodeDirectory`, which the design retains byte-exact as the signing-time-stable identity
  pre-image. The absolute clause is therefore false on the design's own stated retention model.
* **LOCATION:** §12.4, **line 869**, table row 9, second cell. The falsifying disclosure is §12.4
  lines **871–878** (honest-limit paragraph). Mirrors: §12.5 lines 928–930; §12.6 lines 943–947;
  `P11` line 372; `P13` line 374; §8.7 line 638 (Class I); §10.5 line 797; §1.1 line 43.
* **EVIDENCE (commands + observed output):**

  ```
  $ grep -n -i 'team' docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
  869:| team identifier as a **declared, textual or convenience** field | **NOT RETAINED** — no standalone team-identifier field, no team-identifier string in `identity.json`, no team-identifier value in any tracked artifact |
  ```

  The claim is falsified mechanically against the frozen fixture (read-only):

  ```
  $ python3 …  # parse LC_CODE_SIGNATURE -> superblob -> CodeDirectory
  version=0x20400 hashType=2 hashSize=32 nCodeSlots=16 nSpecialSlots=7 codeLimit=259392 pageSize=16384
  teamOffset=145 -> team identifier structurally present in retained CodeDirectory: True (length=10, value redacted)
  ```

  The same document already states the disclosure correctly and once each:

  ```
  372:| **P11** | … The team identifier is structurally embedded in the retained `CodeDirectory` and is disclosed as such; no human-readable field participates | …
  638:| `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` | … the bundle identifier and the team identifier, both re-read from the retained `CodeDirectory`; …
  797:sentences "the exact signed bundle is retained", "no team identifier is retained anywhere", "the
  943:is unavailable by design. **The guarantee does not assert the absence of the team identifier from the
  945:identity pre-image, the team identifier is therefore **structurally embedded inside retained bytes** and is
  ```

  §8.7 Class I (line 638) and §12.6 (lines 943–947) **are already correct and already state the
  disclosure**; §10.5 (line 797) already forbids the absolute sentence as a forbidden string. The
  defective cell at line 869 is the only location that *makes* the falsified absolute claim.
* **ROOT_CAUSE:** The row's first two clauses (no standalone field, no string in `identity.json`)
  are true and correctly scoped; a third clause was appended that silently widened the scope from
  *field* to *artifact*, which is exactly the `MB-1` error §1.1 row 3 claims was removed. The
  document then restates the correction in four places instead of stating the rule once.
* **MINIMAL_CORRECTION:** State the normative rule **once**, in §12.4's honest-limit paragraph, and
  reduce every other location to a reference.

  *Exact replacement for the defective cell (line 869):*

  ```
  | team identifier as a **declared, textual or convenience** field | **NOT RETAINED as a field** — no standalone team-identifier field, no team-identifier string in `identity.json`, and no team-identifier value in any declared, textual or convenience field of any tracked artifact. The sole occurrence is the structural byte range inside the retained `CodeDirectory`; the normative rule and honest limit below are the only place this occurrence is stated |
  ```

  *Exact normative sentence to state once (insert as the first sentence of the honest-limit
  paragraph, replacing the trailing sentence of the current line-871 paragraph):*

  ```
  **Normative privacy rule — stated once, in this paragraph.** No tracked artifact of this design
  carries the team identifier in any declared, textual or convenience field; the only occurrence of
  the team identifier anywhere in the projection is the structural byte range inside the retained
  `CodeDirectory`, which cannot be elided because it is the signing-time-stable identity pre-image.
  Every other section of this document refers to this rule and does not restate it.
  ```

  *Locations that should be reduced to a reference (delete the duplicated restatement, keep only a
  pointer):*
  1. **§12.4 line 877–878** — delete the duplicated "does not claim … 'carries no team identifier'"
     sentence (it re-forbids what line 869's correction already scopes and what §10.5 line 797 owns).
  2. **§12.4 lines 888–889, items 6 and 7** — fold into the normative rule above and delete the
     two list items.
  3. **§12.5 lines 928–930** — replace the two team-identifier sentences with one pointer:
     `The team identifier is likewise not in that list, by the normative rule of §12.4.`
  4. **§12.6 lines 943–947** — replace the restatement with:
     `**The guarantee does not assert the absence of the team identifier from the projection; the normative rule and honest limit of §12.4 govern it.**`
  5. **`P11` line 372** — replace the clause `The team identifier is structurally embedded in the retained `CodeDirectory` and is disclosed as such` with `See the team-identifier rule of §12.4`.
  6. **§8.7 line 638** — keep the Class-I re-verifiability entry (it is a distinct claim about what
     an auditor can recompute) but append `(§12.4)` and drop the words "and is disclosed as such"
     if restated.
  7. **§1.1 line 43** — the historical-change note cites `§7.6` and `§11.4`, neither of which exists
     in this revision; repoint both to `§12.4`.

  **Do not** delete the §8.7 Class-I entry or the §10.5 forbidden-string entry: those are the
  independently required disclosure and the forbidden-phrase list, not duplicates of the rule.
* **BLOCKING:** **YES** — a normative privacy cell is falsified by the design's own retention model.

---

### NR2-2 — `MB-E`: §8.4 *defines* `S8` as derived from the retained payload, contradicting the exact-byte retention model

* **ID:** NR2-2
* **DEFECT:** §8.4's second paragraph defines `S8_VERIFIER_EXTRACTION_BYTES` byte-operationally as
  "the whitespace-stripped `<?xml`…`</plist>` slice plus **one** trailing newline, **derived at
  `N5` from the retained payload re-read from commit `B`'s tree**." That makes `S8`'s *identity* a
  function of regenerating it from the payload, i.e. it promotes the payload→`S8` transformation
  from `OPTIONAL / EXTRA` to identity-defining, and it contradicts §8.4's own third paragraph,
  §8.4's fourth paragraph, §11's byte-discipline row, `P8`, §8.7's closing paragraph, and `N8`
  row 7.
* **LOCATION:** §8.4, **lines 554–559** (paragraph 2), defective clause at **lines 556–557**:
  `derived at N5 from the retained payload re-read from commit B's tree`.
* **EVIDENCE (commands + observed output):**

  ```
  $ sed -n '554,559p' docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
  **`S8_VERIFIER_EXTRACTION_BYTES`** is the operational `codesign -d --entitlements :-` extraction, defined
  byte-operationally and **independently of how the capture was redirected** (the producer's own capture
  merges stderr): the whitespace-stripped `<?xml`…`</plist>` slice plus **one** trailing newline, derived at
  `N5` from the retained payload re-read from commit `B`'s tree. `MEASURED`: the slice is 767 bytes plus the
  newline = **768 bytes**, and its sha256 **is**
  `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
  ```

  The document elsewhere already states the opposite (exact-byte) model:

  ```
  561:**The load-bearing model is exact-byte retention.** `S8`'s **exact bytes** are written at `N5` and
  562:retained byte-exact in `S13`'s tree; they are **not** a member of commit `B`. …
  369:| **P8** | **Exact `S8` retention.** … The payload-to-`S8` **transformation** is not required by this predicate and is not a gate (§8.4) | …
  641:**The phrase "re-derivation of `S8` from the retained payload" is not used in this revision**, because it
  642:would describe the optional transformation of §8.4 rather than the retained exact bytes. What is
  643:re-verifiable is the **retained `S8`**; what is optional is the transformation.
  814:| Payload→`S8` transformation | **optional extra evidence**; `MATCHED` on one fixture only | presenting it as a B1 satisfier, an `N8` requirement, or a re-measurement requirement |
  1060:| 7 | Exact `S8` retention and B1 (`P7`, `P8`) | pinned-input run; then re-measure B1 from the retained `S13` bytes alone, with `codesign` unavailable | …
  ```

  Fixture-resident confirmation that the *transformation* is the optional path (and that the
  retained exact bytes are what B1 measures):

  ```
  $ python3 …  # payload = 803-byte Entitlements payload; transform = DTD http->https, collapse >\s+<, rstrip, +\n
  S8 bytes=768 ; sha256(S8)==B1 constant(§10.2): True
  parsed(S8)==parsed(payload): True
  ```

* **ROOT_CAUSE:** The revision-2 transformation recipe was left inside the *definition* sentence
  while the surrounding paragraphs were rewritten to the exact-byte model during `MB-6` remediation;
  the definition was not rewritten, so the transformation remained identity-defining by grammar even
  though every other location demotes it.
* **MINIMAL_CORRECTION (exact replacement for lines 554–559, one paragraph):**

  ```
  **`S8_VERIFIER_EXTRACTION_BYTES`** is **the exact bytes the verifier's operational
  `codesign -d --entitlements :-` extraction captured at `N5`** — captured directly from the
  verifier-derived extraction and **independently of how the capture was redirected** (the producer's
  own capture merges stderr). Those **exact captured bytes** are the retained and bound object: `N5`
  writes them unchanged, `S13`'s tree retains them byte-exact, and **B1 evaluates `sha256` over those
  retained bytes**, never over a re-derivation. `MEASURED` on the preserved fixture: the captured
  bytes are **768 bytes**, and their sha256 **is** the normative constant of §10.2. The separately
  retained `EMBEDDED_ENTITLEMENT_PAYLOAD` is bound to `S8` by **parsed equality only** —
  `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` — and never by regenerating `S8` from the
  payload.
  ```

  *Sentences to rewrite or delete:*
  1. **Delete** the clause `derived at N5 from the retained payload re-read from commit B's tree`
     (lines 556–557).
  2. **Delete** the transformation recipe `the whitespace-stripped <?xml…</plist> slice plus one
     trailing newline` from the definition; it is already stated once, as `OPTIONAL / EXTRA`
     evidence, at lines 575–589. Delete rather than keep a second copy.
  3. **Re-anchor** the retained "independently of how the capture was redirected" clause to the
     *capture*, not to a derivation, as in the replacement above.
  4. `N8` row 7 (`§14.2`, line 1060) already re-measures "from the retained `S13` bytes alone" and
     needs no change; §1.1 line 48's cross-reference `N8 row 22` must become **`N8` row 7**
     (§14.2 has exactly 20 rows; the S8 retention row is row 7).
* **Load-bearing dependence on the transformation: NONE.** No gate row, predicate, failure code or
  verification check depends on it: `P8` (line 369) excludes it explicitly; §8.4 lines 583–587
  states it is not required by `N8`, not required for B1 re-measurement, and not a Generation-B
  gate; §11's last row (line 814) classifies it as optional; §8.7 lines 641–643 disclaims the
  re-derivation phrase; `N8` row 7 (line 1060) and `N8` row 20 (line 1073) re-measure the retained
  bytes; `V-16` (line 1156) checks topology and self-identity only. The defect is the *definition*,
  not any gate.
* **BLOCKING:** **YES** — `MB-E` is not closed while the definition makes `S8`'s identity depend on
  the payload→`S8` regeneration.

---

### NR2-3 — `MB-G`: `S2`/`S3`/`S4` name the wrong digest home (`S10`), which the sole graph of record and `N6c` do not admit

* **ID:** NR2-3
* **DEFECT:** §3.1's node table assigns `digest in S10` to `S2`, `S3` and `S4`. No
  `S10 ⟸ S2`, `S10 ⟸ S3` or `S10 ⟸ S4` edge exists in §4.4 (the sole graph of record), and §4.2's
  `N6c` permitted record set for `S10` does not admit `S2`/`S3`/`S4` at all. The same section's own
  "Digest homes are single-valued" paragraph and the verifier-side mirror (`N6a`, edges 11–14,
  `P18c`) put all four digests in `S11`. The three cells are the sole contradictory location.
* **LOCATION:** §3.1 lines **162** (`S2`), **163** (`S3`), **164** (`S4`), sixth column.
* **EVIDENCE (commands + observed output):**

  ```
  $ grep -n 'digest in `S10`' docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
  162:| `S2` | … | bytes pinned in `S7`; digest in `S10`; sealed-payload binding in `S9` | …
  163:| `S3` | … | bytes pinned in `S7`; digest in `S10` | …
  164:| `S4` | … | bytes pinned in `S7`; digest in `S10` | …

  $ sed -n '173,174p' …        # §3.1 single-valued paragraph
  **Digest homes are single-valued.** `S1`…`S4` are pinned by the `S7` commit; the verifier computes their
  digests at `N5` and records them in `S11`. `S8`, `S9` and `S11`/`S12` are recorded in `S10`.

  $ sed -n '291,294p;302,307p' …   # §4.4 edges
  11 | `S11` | `S1` | `RECORDS_DIGEST` …   12 | `S11` | `S2` | `RECORDS_DIGEST` …
  13 | `S11` | `S3` | `RECORDS_DIGEST` …   14 | `S11` | `S4` | `RECORDS_DIGEST` …
  22 | `S10` | `S0` | `NAMES_COMMIT` …  23 | `S10` | `S7` | `NAMES_COMMIT` …
  24 | `S10` | `S9` | `NAMES_COMMIT` …  25 | `S10` | `S8` | `RECORDS_DIGEST` …
  26 | `S10` | `S11` | `RECORDS_DIGEST` …  27 | `S10` | `S12` | `RECORDS_DIGEST` …

  $ sed -n '245p' …            # §4.2 N6c permitted record set
  | `N6c` | `S10` `RESULT_MANIFEST` | may record `S0`, `S7`, `S8`, `S9` (commit SHA, tree SHA, member blob ids), `S11`, `S12`; **must exclude itself and `S13`'s commit SHA** |
  ```

* **Answers to the specific questions:**
  * No `S10 ⟸ S2`, `S10 ⟸ S3` or `S10 ⟸ S4` dependency edge exists (verified above). A
    "digest in `S10`" cell therefore implies a graph relation the sole graph of record does not
    carry.
  * `N6c`'s permitted record set is exactly `{S0, S7, S8, S9, S11, S12}` — it does **not** admit
    `S2`/`S3`/`S4`.
  * Edge 8 (`S9 ⟸ S2`, `RECORDS_DIGEST`) is the **seal-time payload binding** — the seal binds the
    sealed `Entitlements` payload to the rendered entitlements. It is a *binding*, not `S2`'s
    identity/digest home (and §3.1's own cell already labels it "sealed-payload binding in `S9`").
    Edge 10 (`S8 ⟸ S2`, `RECORDS_IDENTITY`) is the **parsed-policy identity binding**
    (`parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`, where the embedded payload is `S2`'s
    sealed bytes). Neither is a digest home.
  * After correction, §4.2 `N6c`, §9.5, `P18c` and §3.1's own single-valued rule agree: the single
    digest home for `S1`…`S4` is **`S11`**.
* **ROOT_CAUSE:** The `S8`/`S9`/`S11`/`S12` forward-recording rule (§3.1 lines 173–178) was
  propagated into the `S8`/`S11`/`S12` node rows but three pre-build rows were left carrying the
  pre-remediation "everything is recorded in the result manifest" phrasing, so three cells assert a
  home that `N6c` forbids and §4.4 never created.
* **MINIMAL_CORRECTION (exact corrected cell text):**
  * `S1` (line 161) — **no change**: ``bytes pinned in `S7`; digest recorded in `S11` ``.
  * `S2` (line 162), sixth cell →
    ``bytes pinned in `S7`; digest recorded in `S11` (edge 12); seal-time payload binding in `S9` (edge 8)``
  * `S3` (line 163), sixth cell →
    ``bytes pinned in `S7`; digest recorded in `S11` (edge 13)``
  * `S4` (line 164), sixth cell →
    ``bytes pinned in `S7`; digest recorded in `S11` (edge 14)``

  **Every mirror was checked; none needs a text change:** §3.1 lines 173–178 (already `S11`);
  §4.2 `N6a` line 243 (already `S11` may record `S1`…`S4`); §4.2 `N6c` line 245 (already excludes
  `S1`…`S4`); §4.4 edges 11–14 lines 291–294 (already `S11`); `P18c` line 381 (already `S11`);
  §9.5 lines 696–702 (the digest-holder set `S8, S9, S11, S12, S10` is correct — `S11` is the
  holder); §9.6 lines 710–711 (package membership, unaffected). §3.3's declared edge count **28**
  is unchanged by this correction.
* **BLOCKING:** **YES** — three node rows name a digest home the graph of record does not carry and
  `N6c` forbids.

---

### NR2-4 — independent sweep

#### NR2-4a — edge 8's `RECORDS_DIGEST` names no declared seal field, so the "sealed-payload binding in `S9`" digest resolves to nothing

* **ID:** NR2-4a
* **DEFECT:** §4.4 edge 8 types the `S9 ⟸ S2` relation as `RECORDS_DIGEST`, and §3.1's `S2` cell
  calls it a "sealed-payload binding in `S9`". But no declared field of `identity.json` carries a
  rendered-entitlements (`S2`) digest. §8.2's field list (lines 495–499) records the CodeDirectory
  identity class, `codeLimit`, page size, the slot digests, the elided-blob digests, the bundle
  identifier, the authority tuple, `B`'s parent SHA and the projection path list — no `S2` digest.
  §8.4 (lines 570–573) further states the `−5` slot's pre-image is the **811-byte blob** and the
  803-byte payload is bound only **transitively**. A digest recorded in `S9` is inside §9.5's
  retention domain ("this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`)"), so this is
  a claimed digest home that resolves to nothing.
* **LOCATION:** §4.4 line **288** (edge 8); §3.1 line 162; §8.2 lines 495–499; §9.5 line 696.
* **EVIDENCE:** command output above (edge 8 row; `identity.json` field list at lines 495–499 has no
  `S2` digest entry); §8.4 lines 570–573.
* **ROOT_CAUSE:** The seal relation is a **byte/parsed binding** (the sealed `Entitlements` blob and
  its 803-byte payload are retained byte-exact in `B`'s tree, and the payload is byte-identical to
  the standalone rendered entitlements file, `MEASURED`), not a digest recording. It was typed as
  `RECORDS_DIGEST` alongside the genuine digest edges.
* **MINIMAL_CORRECTION:** reclassify the edge to the binding class already used for the extraction
  relation (edge 10), which removes the phantom digest without adding a field:

  ```
  | 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 | PASS |
  ```

  and in the `S2` row of §3.1 use `seal-time payload binding in `S9` (edge 8)` as in NR2-3. (The
  alternative — adding a rendered-entitlements digest field to §8.2's `identity.json` declared field
  list — is *not* preferred: it adds tracking surface and a second digest home for the same value.)
  `I-1`/`V-4`/`V-5` count rows and rank discipline, not edge types, so the 28-edge echo is
  unchanged.
* **BLOCKING:** **YES** — a digest home that resolves to nothing is a retention-closure defect
  (`P20`/§9.5).

#### NR2-4b — §3.1's `S9` identity cell sends the CodeDirectory identity class to `S10`, where `N6c` forbids it and §8.2/§8.6 place it in the seal

* **ID:** NR2-4b
* **DEFECT:** §3.1's `S9` row says "its own commit SHA **and the CodeDirectory identity class**,
  both recorded forward in `S10`". §8.2 (line 496) and §8.6 (lines 613–615) record the
  `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` in the seal's own `identity.json` — which is inside
  `B`'s tree, i.e. **not** forward — and §4.2 `N6c` (line 245) admits `S9` into `S10` only as
  "(commit SHA, tree SHA, member blob ids)". §4.4 edge 24 is `NAMES_COMMIT`, not `RECORDS_DIGEST`.
  The cell is therefore self-contradictory and names an `S10` home that does not exist.
* **LOCATION:** §3.1 line **166** (`S9`), sixth cell.
* **EVIDENCE:** `sed -n '166p'` (cell text) vs `sed -n '495,499p'` / `sed -n '613,615p'` (identity.json
  records the CodeDirectory identity class) vs `sed -n '245p'` (`N6c` restricts `S9`) vs §4.4 edge
  24 (line 304, `NAMES_COMMIT`).
* **ROOT_CAUSE:** The `S9` row conflates the two identity layers that §8.6 explicitly says are
  "never conflated": the repository object identity (commit `B`, recorded forward in `S10`) and the
  code-signing structural identity (`identity.json`, retained in `B`'s own tree).
* **MINIMAL_CORRECTION (exact corrected cell text, line 166):**

  ```
  its own commit SHA, recorded forward in `S10` (edge 24) and in the tracked run ledger; the `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` is recorded in the seal's `identity.json` inside `B`'s own tree (§8.2) and is re-derivable from `B`'s retained bytes (§8.6)
  ```
* **BLOCKING:** **YES** — a node's Identity/digest home cell is self-contradictory and names a
  forbidden `S10` record.

#### NR2-4c — stale cross-references on the `S8`/privacy surface

* **ID:** NR2-4c
* **DEFECT:** Three cross-references in §1.1's change table point at locations that do not exist or
  are wrong, two of them on the `S8`/team-identifier surface:
  1. line 43 cites `§7.6` and `§11.4`; this revision has §7.1–§7.4 and §11 has no subsections
     (verified: no `### 7.6` / `### 11.4` headings exist).
  2. line 48 cites `N8 row 22`; §14.2 has exactly **20** rows and the `S8` retention row is row
     **7**.
  3. line 44 cites `§14 V-8/V-9`; `V-8`/`V-9` are rows of §15.
* **LOCATION:** §1.1 lines **43**, **44**, **48**.
* **EVIDENCE:**
  ```
  $ grep -n -E '^#{2,3} (7\.6|11\.4)' …   # -> no output (NO SUCH HEADINGS)
  $ awk 'NR>=1052 && NR<=1073' … | grep -c -E '^\| [0-9]+ \|'   # -> 20   (§14.2 rows)
  $ grep -n 'row 22' …                    # -> line 48 only
  ```
* **ROOT_CAUSE:** Revision-2 section/row numbering was carried into the revision-3 change table
  after the sections were renumbered (the `OD-1(b)` machinery removal shifted §7 and §11, and
  `N8` lost rows).
* **MINIMAL_CORRECTION:** line 43 `§7.6`→`§12.4`, `§11.4`→`§12.4`; line 48 `N8 row 22`→`N8 row 7`;
  line 44 `§14 V-8/V-9`→`§15 V-8/V-9` (or `§3.3`).
* **BLOCKING:** **NO** (documentation hygiene; no normative content depends on the pointers, but
  they must be fixed in the same remediation pass because they are the audit trail for `MB-1` and
  `MB-6`).

#### NR2-4d — privacy battery (self-verified) and negative leak check

* **ID:** NR2-4d
* **DEFECT:** none found beyond NR2-1; reported as the required independent privacy verification.
* **LOCATION:** whole subject document.
* **EVIDENCE (observed counts):**
  ```
  $ grep -o -E '\b[0-9a-f]{64}\b' … | wc -l                  # -> 4
  $ grep -n -E '\b[0-9a-f]{64}\b' … | cut -d: -f1            # -> 7 559 598 763
  $ grep -n -E '(/Users/|/home/|/var/folders/|/private/var/|~/|\$HOME)' …   # -> no output (0)
      # note: the path tokens on this line are the scanner's own pattern arguments, not transcribed values
  $ grep -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' … | wc -l      # -> 0
  $ grep -o -E '<user-home>|<repo-root>' … | sort | uniq -c  # -> 1 <repo-root> ; 1 <user-home>
  ```
  The four 64-hex strings are all non-personal digest constants: line 7 = the revision-2 spec
  sha256; lines 559 and 763 = the `B1` constant (§10.2); line 598 = `sha256(CodeDirectory)` (§8.5,
  re-derived from the fixture and matched). **No absolute local filesystem path, no email-shaped
  token, and no concrete home-directory prefix appears.** No raw-discovery digest is retained:
  `sha256(host-discovery.json)`, `sha256(stage-b-v2-run-config.json)` and
  `sha256(codesign-entitlements.txt)` are each **absent** from the spec (boolean membership tests).
  Negative leak checks on the fixture values: the fixture's 10-character team-identifier value, its
  one email-shaped token, and its designated-requirement expression are each **absent** from the
  spec (`spec.contains(value)` = False; counts only, values never transcribed). The only
  team-identifier occurrence in the spec is the literal field name `teamOffset` in §12.4's honest
  limit.
* **ROOT_CAUSE:** n/a (verification).
* **MINIMAL_CORRECTION:** none required for tracked bytes. The privacy defect on this surface is
  **the claim** at line 869 (NR2-1), not a leak.
* **BLOCKING:** **NO** — but the battery must be re-run after the NR2-1 edit, because that edit
  touches the only team-identifier paragraph.

---

## 2. Corrected canonical values

* **Digest home, `S1`:** `S11` (§4.4 edge 11; §3.1 paragraph; `N6a`; `P18c`). Cell already correct.
* **Digest home, `S2`:** `S11` (§4.4 edge 12; §3.1 paragraph; `N6a`; `P18c`). The `S9` relation
  (edge 8) is the seal-time payload **binding**, not a digest home.
* **Digest home, `S3`:** `S11` (§4.4 edge 13). The `S9` and `S4` rows of `S10` never apply.
* **Digest home, `S4`:** `S11` (§4.4 edge 14).
* **Exact `S8` load-bearing model, one sentence:** `S8_VERIFIER_EXTRACTION_BYTES` **is** the exact
  bytes the verifier-derived extraction captured at `N5`, retained byte-exact and hashed by `B1` as
  those retained bytes, while the separately retained embedded entitlement payload is bound to it by
  **parsed equality only** and the payload→`S8` transformation is `OPTIONAL / EXTRA` and
  non-load-bearing.
* **Exact privacy rule, one sentence:** No tracked artifact of this design carries the team
  identifier in any declared, textual or convenience field; the only occurrence is the structural
  byte range inside the retained `CodeDirectory`, which cannot be elided because it is the
  signing-time-stable identity pre-image.

---

## 3. Verdict

`NR2_BLOCKED_WITH_COMMENTS`

Blocking findings: **NR2-1, NR2-2, NR2-3, NR2-4a, NR2-4b**. Non-blocking comments:
**NR2-4c, NR2-4d**.

---

## 4. `NON_ACTIVITY` statement

`NON_ACTIVITY`: this lane is `REVIEW_ONLY`. Exactly one file was written — this memo. No other
repository file was created, modified, renamed or deleted; no candidate/spec edit was applied. The
only git write commands executed were `git add` and `git commit` of this memo on the lane branch
`agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR2`. Nothing was pushed. No
subagent or child agent was spawned. The Stage-B fixture
`.stage-b-build/StageBSandboxRunner.app` (3 regular files, 4 directories, 0 symlinks — verified)
was read read-only by a local parser; it was not built, signed, mutated, launched, or inspected
with `codesign`. No personal value (team-identifier string, certificate common name, email address,
personal name) and no local-user-home path was transcribed into this memo; such values are referred
to only by field name.
