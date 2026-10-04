# RR3 — Security / Tier-1 / Privacy Certification

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RR3` — independent `REVIEW_ONLY` certifier, scope **SECURITY / TIER-1 / PRIVACY**
**Verdict:** **`RR3_BLOCKED`** (2 material blockers)

---

## 0. Isolation preflight

```
repository_root=<repo-root>
worktree_path=<user-home>/Repos/video-intelligence-pipeline-gate0-lanes/RR3
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR3
base_sha=6b4ee26483ccadb399483f039d3901d00740f42a
head_sha=6b4ee26483ccadb399483f039d3901d00740f42a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RR3-security-tier1-privacy.md
```

**Placeholder statement (explicit).** `<repo-root>` and `<user-home>` are placeholders substituted for the
two absolute local path values. Neither concrete absolute path nor any local username / home-directory
prefix is transcribed into this file, per the spawn contract's privacy rule. `head_sha == base_sha`; no
`BLOCKED` memo is required. Worktree was clean (`git status --porcelain` empty) before this memo was
written. Every command was run with cwd `worktree_path`.

### 0.1 Effective model / reasoning — verified from my own DSH session descriptor

Read from my own session record (`<user-home>/.dsh/sessions/--…-gate0--/5be229b1-….jsonl.zstd`),
`subagent/descriptor` record, verbatim values:

```
provider=deepseek-official  agentModel=deepseek-flash  agentReasoningEffort=high
origin=subagent  delegationDepth=1  mode=continuable
parentSession=session-b24e80aa-b6e0-45b3-a8ac-f5272bfd5c06
sandbox= danger-full-access (source: delegation)   approval policy=never
```

Effective model/reasoning is **`deepseek-official` / `deepseek-flash` / `high`** — matches the required
lane policy.

### 0.2 Subject verification (independent, from worktree bytes)

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `SPEC_PATH` blob | `7778b5cf57653e9eee1ec102031096c5d9446400` | `git rev-parse HEAD:<path>` → same | MATCH |
| `SPEC_SHA256` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` | `git cat-file blob … \| shasum -a 256` → same | MATCH |
| `SPEC_LINES` | `1251` | `git cat-file blob … \| wc -l` → `1251` | MATCH |
| `DESIGN_RULING_BLOB` | `8259d48aac1bac40878a5288fc70e95f353431ac` | same | MATCH |
| `COORDINATOR_STATE_BLOB` | `d970489b68a9c28b4e44cb2ab989237ab3adb5d6` | same | MATCH |
| C² rev-6 blob | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` → same | MATCH |
| frozen commit | `6b4ee26483ccadb399483f039d3901d00740f42a` | `git rev-parse HEAD` → same | MATCH |

No candidate-identity mismatch.

---

## 1. Material blockers

### `RR3-MB-1` — `CLASS: MATERIAL_BLOCKER` — live absolute "no team-identifier value in any tracked artifact" in the very table that purports to disclose the residual

**Exact quote (frozen spec §12.4, line 869):**

> `| team identifier as a **declared, textual or convenience** field | **NOT RETAINED** — no standalone team-identifier field, no team-identifier string in `identity.json`, no team-identifier value in any tracked artifact |`

**Why it is a material blocker (MB-1 class residual).** The third clause is an unconditional absolute over
**any tracked artifact**. Commit `B`'s tree **is** tracked evidence (§3.1 `S9` row; §9.6), and it retains
the `CodeDirectory` byte-exact (§8.3 row 5). The team identifier is structurally embedded in that retained
`CodeDirectory`. The spec says so itself, two paragraphs later, and forbids the very claim line 869 makes:

- §12.4 line 871–878: the team identifier "**is structurally embedded** inside the retained `CodeDirectory`
  blob … **cannot be erased**"; and `this specification **does not** claim that the retained projection
  "carries no team identifier" — that claim is **false and must never be written about this design**`.
- §8.7 line 638, class `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES`: "the bundle identifier and the
  team identifier, **both re-read from the retained `CodeDirectory`**".
- §12.6 lines 943–947: "**The guarantee does not assert the absence of the team identifier from the
  projection**".
- §10.5 line 797 lists "no team identifier is retained anywhere" among sentences that are "**false about
  this design and must never be written**".

So line 869 contradicts §8.7, §12.4's own next paragraph, §12.6 and §10.5, and is a false privacy claim
about the retained projection — the exact `MB-1`/`P-MB-16` class that §1.1 row 3 and the run ledger claim
is "removed and forbidden".

**Independent fixture re-measurement (read-only; no personal value transcribed).** Against
`<repo-root>/.stage-b-build/StageBSandboxRunner.app` (permitted read-only inspection):

```
CodeDirectory sha256 = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
CodeDirectory version 0x20400, hashType 2 (SHA-256), hashSize 32, nCodeSlots 16,
  nSpecialSlots 7, codeLimit 259392, pageSize 2^14
teamOffset field = 145 ; a 10-character printable value is present at that offset
  (presence/length/printability only — the value is NOT_OBSERVED and not transcribed)
```

The retained `CodeDirectory` is a projection member of tracked commit `B`, so a team-identifier value
**does** exist in a tracked artifact. The clause is false.

**Counter-reading, stated honestly.** The row's field-class header is scoped to "as a declared, textual or
convenience field", so the third clause could be read as "no *such* value in any tracked artifact". That
reading is not available on the literal text — the clause is unqualified, and its two neighbours ("no
standalone team-identifier field", "no team-identifier string in `identity.json`") are each explicitly
form-scoped while this one escalates to "any tracked artifact". Either way the sentence as frozen is at
minimum a live absolute that §10.5 and §12.4 declare false and forbidden, and it should be corrected to
the minimization form. This certification does not accept it as closed.

### `RR3-MB-2` — `CLASS: MATERIAL_BLOCKER` — false Tier-1 gate-coverage claim; `P22` is named by no gate row

**Exact quote (frozen spec §14.2, lines 1048–1050):**

> `Every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by at least one row, and the check that no predicate is unguarded is `V-10`.`

**Mechanical re-derivation (my own extraction over the frozen spec bytes):**

```
predicate rows in §5.2 (| **P…)        : 29  (P1…P25 incl. P3a/b, P5a/b, P18a/b/c)
distinct predicate ids named in the 20 §14.2 table rows : 28
P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15 P16 P17
P18a P18b P18c P19 P20 P21 P23 P24 P25
predicates NOT named by any §14.2 row                    : ['P22']
```

`P22` (§5.2 line 385) is "**Tier-1 gate.** Every §14.2 prerequisite exists and verifies" and is
`MACHINE_REQUIRES_TIER1`. It is named by no gate row. Consequences:

1. the §14.2 sentence quoted above is **false** as frozen;
2. `V-10` (§15 line 1150) states the expected result "zero unguarded"; its own criterion cannot be
   satisfied, so `V-10` cannot report `PASS` on this text;
3. the same paragraph (line 1075) attributes "`P22`'s gate-coverage clause" to `P22`, but the gate-coverage
   predicate is `P23` (§5.2 line 386) — a misattribution that is the likely origin of the gap;
4. the run ledger's independent static-check table asserts "predicates named by ≥1 gate row 29/29 PASS"
   (ledger line 338) and "tier-1 gate rows 21/21 PASS" (ledger line 329). Both are mechanically false
   (28/29 named; the §14.2 table has **20** rows, matching §3.3's declared echo of 20 and `V-14`). The
   parent's own coverage instrument therefore did not actually detect the gap.

**Honest note on severity.** `P22` is the gate aggregate, and a reviewer could argue it is self-guarding
by the gate table as a whole rather than requiring a row that names it. This certifier records it as a
material blocker because the specification's own normative closure sentence and `V-10`'s stated expected
result are falsified by the frozen bytes, so the Tier-1 "no predicate is unguarded" guarantee is not
demonstrated; the parent may adjudicate whether the correct remedy is a naming row or a corrected
criterion. Either way the sentence, `V-10`'s expected result, and the ledger's `PASS` rows are wrong.

---

## 2. Non-blocking findings

- **`RR3-NB-1` (`NON_BLOCKING`) — wrong predicate cited for the raw-discovery prohibition.** §12.3
  line 851: "`P24` enforces this over the generation's tracked artifacts." `P24` (§5.2 line 387) is
  *Envelope-reference acceptance*; the raw-discovery prohibition is **`P25`** (§5.2 line 388, failure code
  `RAW_DISCOVERY_RETAINED` §13.1 line 1003, gate row 18 line 1071). The prohibition and its instruments
  exist; only the citation is wrong. Traceability defect, not a missing control.
- **`RR3-NB-2` (`NON_BLOCKING`) — "none is described as enforced" is literally false document-wide.**
  §5.2 line 395: "Every predicate in §5.2 is therefore `MACHINE_REQUIRES_TIER1`, and none is described as
  enforced anywhere in this document." But MACHINE_REQUIRES_TIER1 predicates are described as enforcing at
  §9.3 line 671 ("enforced structurally … mechanically by `P16`"), §12.3 line 851 ("`P24` enforces this"),
  and §12.4 line 880 ("what `P13` enforces within its stated domain"). `V-10`'s "zero enforcement claims"
  is scoped to §5.2 rows, so `V-10` may still pass; the document-wide claim is nonetheless falsified. The
  substantive tier honesty is intact (the spec repeatedly states the capabilities do not exist).
- **`RR3-NB-3` (`NON_BLOCKING`) — stale section cross-references in the §1.1 change-log.** Row 3 cites
  "§7.6" / "§11.4" (revision 3 has §7.1–§7.4 and the team-identifier rule at §12.4). Row 4 cites "§14
  `V-8`/`V-9`" (they are §15). Row 8 cites "`N8` row 22" (the revision-3 gate has 20 rows). Row 9 cites
  "§4.2" for the structural-vocabulary proof (it is §12.4). Row 13 cites "§15" for the two closure domains
  (they are §16.2). Non-normative change-log, but the disposition cells use present-tense "now states …
  (§11.4)" phrasing, so the references are stale in the revision-3 direction.
- **`RR3-NB-4` (`NON_BLOCKING`) — residual disclosure names a narrower class than the measured population.**
  §12.6 states the guarantee's exact scope, preserves historical review/audit documents, forbids new
  occurrences, and records `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` for appearances "inside a historical
  review/audit memo". Measured at HEAD, the concrete local-home-prefix class occurs in **208** tracked
  files — including the unchanged normative renderer `scripts/stage-b-render-entitlements.py` and the formal
  state surface `docs/gates/gate0/COORDINATOR_STATE.md` — and the architecture authority itself records the
  build-path substring as "already present in 198 tracked files"
  (`docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md` line 362). The spec makes no
  false claim (it does not assert repository cleanliness, and the forward rule binds new/modified
  documents), but the residual is described as a memo-class residual while the population is
  repository-wide and non-memo. Recorded for completeness; no value is transcribed.
- **`RR3-NB-5` (`NON_BLOCKING`) — ledger static-check rows false.** Ledger §11 "tier-1 gate rows 21/21
  PASS" (spec table: 20) and "predicates named by ≥1 gate row 29/29 PASS" (measured: 28/29). The ledger is
  not the frozen specification, but it is the frozen candidate's parent-verification record and it
  corroborates `RR3-MB-2`.

---

## 3. Positive confirmations (re-derived, not trusted from the prompt/ledger/prior reviewers)

1. **A′ projection — `CLASS: POSITIVE_CONFIRMATION`.** §2.1 lines 82–88: the tracked object is
   "**`SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL`** — a **privacy-reduced projection** of the signed build output
   … It is **not** the naive complete signed `.app` byte tree, and it is **not** the exact signed bundle."
   The sentence *"the exact signed bundle is retained"* appears **only** as a quoted falsehood (§2.1
   lines 87–88; §10.5 line 797) — never as a claim. Only the governed projection is authorized for tracked
   retention (DR-5, §2.2 line 102; §12.6).
2. **Requirements / CMS elision — `POSITIVE_CONFIRMATION`.** §8.7 lines 627–630 elide both blobs with
   digests "retained only as seal-time measurements"; line 632–634 states normatively: "**A retained digest
   of an elided object is evidence of the digest recorded at seal time.** It is **not** evidence that a
   later auditor can reconstruct or semantically inspect the elided bytes." Independently measured:
   `Requirements` blob = 220 B, `CMS-Signature` blob = 4,792 B, `sha256(Requirements)` == special slot −2.
3. **No personal-value retention — `POSITIVE_CONFIRMATION`** (with the caveat of `RR3-MB-1` on the
   team-identifier row). §12.4 lines 864–867: certificate common name, email address, personal name,
   designated-requirement expression all `**NOT RETAINED**`; line 868 forbids a certificate-subject digest
   used as a proxy for that expression and forbids the CMS digest as a stable identity term. §8.7 line 630
   records that semantic inspection of the CMS blob "including the certificate chain, the leaf common name,
   and any email address — is **unavailable by design**".
4. **No raw discovery — `POSITIVE_CONFIRMATION` on substance.** §12.3 line 846: "**No raw-discovery bytes,
   digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run
   ledger.**" It now has a named predicate (`P25`, §5.2 line 388), a named failure code
   (`RAW_DISCOVERY_RETAINED`, §13.1 line 1003) and a gate row (row 18, line 1071) — not prose alone. The
   `RR3-NB-1` citation error does not remove the control.
5. **`N8` / Tier-1 gate — `POSITIVE_CONFIRMATION` on the gate's existence and instruments.** §14.2 exists
   with 20 rows; its evaluator is named ("the **verifier role**") and its recording artifact is named
   ("`tier1_gate_state` in `S11` and … the pre-entry record in the tracked run ledger"), lines 1045–1047.
   No predicate is described as enforced **inside §5.2**; §5.1 scopes the `MACHINE_AVAILABLE_NOW`
   emptiness claim to §5.2's predicate rows only (lines 347, 352–354); no §5.2 row is
   `MACHINE_AVAILABLE_NOW` (lines 390–395). `N8` is an explicit, named, mechanically evaluated
   precondition with a failure code (`GENERATION_B_TIER1_GATE_UNMET`), not a sentence. The coverage
   **claim** fails → `RR3-MB-2`.
6. **Exact `S8` retention and the payload→`S8` transform — `POSITIVE_CONFIRMATION`.** The exact
   verifier-extraction bytes are retained byte-exact in `S13`'s tree and bound (§3.1 `S8` row; §8.4;
   `P8` line 369). B1 evaluates `sha256` of **those retained bytes**, not a re-derivation (§8.4 item 1;
   §10.2). The embedded payload is retained and bound by the `CodeDirectory` slot — with the
   **slot-binding precision** that the slot pre-image is the **811-byte blob**, `EMBEDDED_ENTITLEMENT_PAYLOAD = blob[8:]`
   (§8.4 item 2, lines 568–573). My own fixture measurement confirms the spec's precision:
   `slot(-5) == sha256(811-byte Entitlements blob)` **True**;
   `slot(-5) == sha256(803-byte payload)` **False**; `parsed(S8) == parsed(payload)` **True**;
   `S8` = 768 B, `sha256(S8)` = `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` = the B1
   constant. The payload→`S8` **transformation** is optional extra evidence, `NON_LOAD_BEARING`, absent
   from every gate row (no §14.2 row names it, including row 7 and row 20), absent from `P8`, and absent
   from every verification check (§8.4 bullets, lines 575–589; §8.7 lines 641–643; §11 byte-table row).
7. **Allowlist — `POSITIVE_CONFIRMATION`.** §9.7 declares both constants with governing authority (C² rev-6
   and the renderer it declares `MUST NOT CHANGE`), explicitly "**not** inferred from the measured bundle",
   and forbids defining the permit set from `S2`, `S8` or the measured bundle (line 744). They match the
   repository: `scripts/stage-b-render-entitlements.py` emits exactly the three permitted keys;
   `src/gate0/feasibility/macos_stage_b_verdict.py` `DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS` is
   exactly the four prohibited keys (and `PROHIBITED_NETWORK_ENTITLEMENT_KEYS` is the two
   `com.apple.security.network.*` keys). `P10` is stated unconditional and evaluated on every generation
   (lines 741–743), and passing `P10` never weakens B1.
8. **`S9` measurement binding and CodeDirectory identity — `POSITIVE_CONFIRMATION`.** Commit `B` is "the
   one lawful measurement subject" (§3.1 `S9` row line 166); `P6` (line 367) requires measurement from `B`
   alone with no caller-supplied argument and no producer-authored path, and §8.1 records that the
   `--app`-style selection channel is removed. §8.5 states the identity precisely as
   `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`, "stable against CMS signing-time variation when all
   CodeDirectory inputs remain identical", and explicitly "**not** universally "re-sign invariant"" — the
   forbidden phrase appears only inside that prohibition (grep: line 594). §8.6 excludes the CMS digest as
   a stable identity term ("changes on every re-sign … must never be used as a stable identity term").
9. **Privacy scope statement — `POSITIVE_CONFIRMATION`** with `RR3-NB-4`. §12.6 states the guarantee as a
   minimization guarantee binding four named surfaces, distinguishes historical review/audit documents as
   preserved evidence, records `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`, and binds a forward rule with
   `<repo-root>` / `<user-home>` placeholders and a pre-commit scan. It does **not** claim the repository's
   credential-only secret scanner is an instrument for the personal-value class: §12.4 lines 898–900 states
   the scan "matches credential patterns only and has **no** email or personal-name pattern, so a leak of
   the personal-value class would be invisible to the existing audit; that is recorded as a
   forward-compliance obligation, not a solved problem", and §15 lines 1164–1167 repeats that `V-20`
   cannot be satisfied by that scan.
10. **No new architecture — `POSITIVE_CONFIRMATION`.** No correction in this revision alters A′. A′ remains
    the selected architecture (§1.2, §2.1); the `OD-1(b)` branch layer is removed, not replaced; the two
    proposals that would have altered A′ (elide the `CodeDirectory`; freeze the payload→`S8` algorithm)
    are recorded `REJECTED` (ledger §5), and the frozen spec's §8.4/§8.7 preserve the
    `CodeDirectory`-as-identity-pre-image binding.

---

## 4. `NOT_OBSERVED` register

`NOT_OBSERVED` is an availability/status condition (AGENTS.md rule 6), not an evidence class. The
following were **not observed** and are not transcribed anywhere in this memo:

| Item | Status |
|---|---|
| the elided `Requirements` blob bytes | `NOT_OBSERVED` — elided by design; only its digest/slot relation was re-measured |
| the elided `CMS-Signature` blob bytes and the certificate chain | `NOT_OBSERVED` — elided by design |
| the team-identifier string value at `teamOffset` | `NOT_OBSERVED` — presence, length and printability measured only; value not read out or transcribed |
| the human-readable certificate common name, email address, personal name, designated-requirement expression | `NOT_OBSERVED` — not inspected, not transcribed |
| concrete local username / home-directory prefix | `NOT_OBSERVED` — never transcribed; `<repo-root>` / `<user-home>` placeholders used |
| any runtime execution, build, signing, `codesign` mutation, probe, network/provider activity | `NOT_OBSERVED` — none performed; no runtime `PASS` is claimed |
| the elided members' internal magic / reconstructability | `NOT_OBSERVED` — and per §8.7 not recoverable from the retained projection |

No runtime `PASS` is claimed for Gate 0, Stage B, the specification, or any generation.

---

## 5. Verdict

**`RR3_BLOCKED`.** Two material blockers in the SECURITY / TIER-1 / PRIVACY scope:

1. `RR3-MB-1` — §12.4 line 869 live absolute "no team-identifier value in any tracked artifact",
   contradicting the retained `CodeDirectory`, §8.7, §12.4's own disclosure, §12.6 and §10.5 (the
   forbidden `MB-1` class).
2. `RR3-MB-2` — §14.2's Tier-1 gate-coverage claim is false; `P22` is named by no gate row, `V-10` cannot
   produce its stated "zero unguarded" result, and the ledger's `29/29` / `21/21` `PASS` rows are
   mechanically false.

No remediation was performed in this lane. This memo is the only file this lane wrote; it was committed
with `git add` of this single path and no push.
