# CR3 — Security / `S9` seal / `S8` / Tier-1 gate — independent certification memo

**Lane:** `CR3-security-seal-s8-tier1` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Mode:** `REVIEW_ONLY` · **Base:** `controller/gate0/portfolio-v1` @ `01d479440fa303bfd9e663d732f36b369c65f00c`
**Scope:** build-output seal (`S9`), `P10`/`P11`, `S8`/B1, privacy projection, CDHash claim, `N8` Tier-1 gate, target-safety deferral.
**Method:** every figure re-derived from the preserved fixture and repository bytes. No declaration trusted, including this prompt's.
**Verdict:** `CR3_BLOCKED` (blocking conditions §7).

---

## 1. Verified frozen identity

| Item | Required | Observed | Verdict |
|---|---|---|---|
| commit | `01d479440fa303bfd9e663d732f36b369c65f00c` | `01d479440fa303bfd9e663d732f36b369c65f00c` | MATCH |
| path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | same | MATCH |
| blob | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | MATCH |
| sha256 | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | same (commit object and worktree) | MATCH |
| lines | `1099` | `1099` | MATCH |

Worktree copy is byte-identical to the frozen blob; no tracked modification. Effective model/reasoning: `provider=deepseek-official`, `model=deepseek-flash`, `reasoningEffort=high` — read from my own DSH session descriptor `request/header` record and from `~/.dsh/settings.yaml` `agent-default-model`. Requirement satisfied; no `MODEL_VERIFICATION_BLOCKED`.

```
$ git rev-parse --abbrev-ref HEAD ; git rev-parse HEAD
controller/gate0/portfolio-v1
01d479440fa303bfd9e663d732f36b369c65f00c
$ git rev-parse 01d4794…:<path>            -> 1c0bc3e95ceee06935f35fae407ea01389ca9550
$ git cat-file -p 01d4794…:<path> | shasum -a 256
37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43  -
$ git cat-file -p 01d4794…:<path> | wc -l  -> 1099
$ zstdcat ~/.dsh/sessions/…/session-83e63a82-….v3.jsonl.zstd | grep -o '"config":{[^}]*}'
{"config":{"provider":"deepseek-official","model":"deepseek-flash","reasoningEffort":"high","maxTokens":256000}
```

---

## 2. Evidence log (commands → observed)

All commands read-only. `$ROOT` = repository root (absolute path deliberately not transcribed). `$APP` = `.stage-b-build/StageBSandboxRunner.app`.

```
# fixture identity
$ find $APP -type f | wc -l                 -> 3
$ find $APP -type d | wc -l                 -> 4
$ find $APP -type l | wc -l                 -> 0
$ stat -f "%N %z" $APP/Contents/MacOS/StageBSandboxRunner $APP/Contents/Info.plist \
      $APP/Contents/_CodeSignature/CodeResources
…/StageBSandboxRunner 279856 ; …/Info.plist 514 ; …/CodeResources 2200

# Mach-O LC_CODE_SIGNATURE + superblob (python3 struct, big-endian superblob)
file_size 279856 ; LC_CODE_SIGNATURE cmd_off 4184 cmdsize 16 dataoff 259392 datasize 20464
sig_end 279856 == EOF? True
superblob magic=0xfade0cc0 length=7248 count=5 datasize=20464
  [0] type=0     offset=52    length=892   magic=0xfade0c02 end=944
  [1] type=2     offset=944   length=220   magic=0xfade0c01 end=1164
  [2] type=5     offset=1164  length=811   magic=0xfade7171 end=1975
  [3] type=7     offset=1975  length=481   magic=0xfade7172 end=2456
  [4] type=65536 offset=2456  length=4792  magic=0xfade0b01 end=7248
index bytes = 12+8*5 = 52
last blob end 7248 == superblob length 7248 ; superblob_end_abs 266640 ; EOF 279856
bytes after superblob inside LC region: 13216, all_zero: True, nonzero count: 0
gaps between blobs: 0 0 0 0 0

# CodeDirectory
magic=0xfade0c02 length=892 version=0x00020400 flags=0x0
hashOffset=380 identOffset=88 nSpecialSlots=7 nCodeSlots=16 codeLimit=259392
hashSize=32 hashType=2 platform=0 pageSize=2^14 spare2=0 scatterOffset=0 teamOffset=145
identifier: length 56, contains '.' = True (value not recorded)
teamOffset value present = True, length 10 (value not recorded)
code slots matched 16/16 against [i*16384, min((i+1)*16384, 259392))
special -1 == sha256(Info.plist)          True
special -3 == sha256(CodeResources)       True
special -2 == sha256(Requirements blob)   True   (220-byte blob, not a payload)
special -5 == sha256(Entitlements blob)   True   (811-byte blob, not the 803-byte payload)
special -7 == sha256(DER-Entitlements blob) True (481-byte blob)
special -4, -6 = 0x00*32 (unused)
sha256(CodeDirectory) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
spec L460 records         7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc

# S8 / B1
capture size 1861 ; xml_start 1093 ; slice [<?xml … </plist>] length 767 ; bytes after </plist> = b'\n'
slice + one newline = 768 bytes
sha256(stripped slice + newline) = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
spec L439 constant               = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
entitlements blob 811 ; payload 803 ; payload == standalone rendered file: True (sha256 head 3a2c93d0)
parsed(S8) == parsed(payload): True ; parsed key count 3 = exactly PERMITTED_ENTITLEMENT_KEYS
CodeResources files={} files2={}

# claimed payload→S8 transformation, stepwise
has http DTD: True ; after http→https: 804 ; inter-tag `>\s+<` runs: 18 ; after collapse: 768
after rstrip: 767 ; +newline: 768 ; sha256 = c6e5d058…  ; final == S8 slice+newline: True

# projection totals
member sizes [259392, 514, 2200, 52, 892, 811, 481] ; sum 264342
zlib level 6 of members 1–7 concatenated = 69704 B ; spec L395 "≈ 69 KB"
spec L396 second total 264342 + 759 = 265101 (arithmetic True)

# denominator / occurrence count
$ git ls-tree -r -l edfbd67 | awk '$4!="-"…'   -> 674 blobs, 8011923 bytes
$ git ls-tree -r -l 01d4794 | awk '$4!="-"…'   -> 680 blobs, 8300425 bytes
token "<local-user-path>" in tracked files: edfbd67 -> 206 ; 01d4794 -> 209
$ grep -rn "8,011,923\|8011923\|206" docs/agent-runs/…/ledger.md  -> no match

# §13.2 / closure
§6.2 rows 26 (P1…P26) ; every row class = MACHINE_REQUIRES_TIER1
§13.2 rows 23 ; predicates named in §13.2 = 26/26 ; UNGUARDED = [] ; named-but-undeclared = []
§12.1 rows 33 ; codes not named by any predicate = [] ; empty reachability cells = 0
§14 rows 28 (V-1…V-28) ; gate rows with empty machine-check = 0
V-8 expected "count §6.2 rows" = 27 ; V-9 expected "count §12.1 rows" = 34

# provenance / claims
$ grep -rn "GENERATION_SCOPED_ONLY" . (excl. .git) -> 14 hits
   spec L85, L93, L594 ; ledger.md L37, L51 ; LANE-B ×4, LANE-D ×5
$ grep -n "OD-1" docs/gates/gate0/COORDINATOR_STATE.md -> L102 "OD-1…OD-9 remain undecided"
$ grep -n "^### 2\." <spec> -> (none) ; ledger references "spec §2.3" at L55, L56, L122
blank lines in spec = 186 ; spec L1077/ledger §6.1 "187 lines are blank"
table lines 333 (content ≈308, separators 25) ; headings 63 ; other prose 517 ; non-blank 913

# target safety
macos_stage_b_target_safety.py:398-400  def derive_target_safety_state(*, artifact, receipt_intent_label,
                                          run_config_digest, receipt_schema_version, now)  # no inventory param
:428 any(status != "PASS") -> NOT_OBSERVED ; :446-448 entitlement_inventory_digest only tested for digest shape
scripts/target-safety-validate.py:122-152 _entitlement_check ; :125-126 None -> NOT_OBSERVED/SIGNED_BUNDLE_NOT_PRESENT
:261 add_argument("--entitlement-inventory", default=None)
consumers: macos_stage_b_verdict.py:1306, :1488
$ grep -rn TARGET_SAFETY_NOT_VALIDATED --include=* (excl. .git, lane memos) -> spec only at L47, L349, L855, L936
   (all explanatory; absent from §12.1; no predicate/node/producer)

# §13.3 measured claims reproduced
scripts/stage-b-signed-controller.py:544 add_argument("--app", required=True)
scripts/verify-stage-b-sandbox.py:531-539 add_argument = receipt, --repeat-receipt, --allow-real,
   --os-evidence-capture, --target-safety-artifact, --now, --certification-surface  (no app/bundle/digest)
scripts/verify-stage-b-sandbox.py:453 V3_CERTIFICATION_WALK_NOT_YET_WIRED
scripts/stage-b-build-app.sh:11 re-runs discovery inline ; :23 echo "$APP"
$ grep -n "enforced\|enforce" <spec> -> L347 "none is described as enforced anywhere in this document"
   vs L785 "what P16 enforces" ; L510 "enforced structurally" (not a predicate)
```

---

## 3. Findings table

`VERDICT ∈ {CONFIRMED, FALSIFIED, PARTIAL, NOT_OBSERVED}`; `CLASS ∈ {MATERIAL_BLOCKER, NON_BLOCKING, POSITIVE_CONFIRMATION}`.

| ID | CHECK | OBSERVED | EXPECTED | VERDICT | CLASS |
|---|---|---|---|---|---|
| ID-1 | Frozen commit/path/blob/sha256/lines | all five re-derived, worktree clean | match prompt | CONFIRMED | POSITIVE_CONFIRMATION |
| ID-2 | Effective model/reasoning | `deepseek-official` / `deepseek-flash` / `high` (own session descriptor + settings.yaml) | same | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-1 | Fixture composition (L383) | 3 files / 4 dirs / 0 symlinks | 3/4/0 | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-2 | Executable / Info.plist / CodeResources bytes | 279856 / 514 / 2200 | identical to §7.3 rows | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-3 | `LC_CODE_SIGNATURE` offset/length, region EOF | dataoff 259392, datasize 20464, end == EOF | region ends at EOF | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-4 | L406 "the superblob ends exactly at EOF" | superblob ends at abs 266640; 13216 zero-pad bytes to EOF | superblob ends at EOF | FALSIFIED | MATERIAL_BLOCKER |
| FX-5 | Superblob magic / length / count | `0xfade0cc0` / 7248 / 5 | 5 indexed blobs | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-6 | Each blob type/offset/length | (0,52,892)(2,944,220)(5,1164,811)(7,1975,481)(65536,2456,4792) | matches §7.3/§7.4 sizes | CONFIRMED | POSITIVE_CONFIRMATION |
| FX-7 | L390 index "type, offset and length … 12+5×8=52" | index = 5 × (type,offset) 8-byte entries = 52; **length is in each blob header, not the index** | 52 B with type+offset+length | FALSIFIED | MATERIAL_BLOCKER |
| CD-1 | CodeDirectory fields (L404-406) | magic `0xfade0c02`, len 892, ver `0x20400`, hashType 2, hashSize 32, nCodeSlots 16, nSpecialSlots 7, codeLimit 259392, page 2^14 | identical | CONFIRMED | POSITIVE_CONFIRMATION |
| CD-2 | 16 code slots vs code region | 16/16 recomputed and match | 16/16 | CONFIRMED | POSITIVE_CONFIRMATION |
| CD-3 | −1 → Info.plist, −3 → CodeResources | both byte-equal | §7.3 rows 2–3 | CONFIRMED | POSITIVE_CONFIRMATION |
| CD-4 | −2 → Requirements blob, −5 → Entitlements blob, −7 → DER blob | all byte-equal to the full blobs (220/811/481), not to the 803 B payload | §7.4/§7.5 | CONFIRMED | POSITIVE_CONFIRMATION |
| CD-5 | sha256(CodeDirectory) | `7620baf7…58b8bc` | L460 value | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-1 | Slice + newline length and sha256 | 767 + 1 = 768; `c6e5d058…90a0e4` | L439 | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-2 | Blob vs payload attribution | blob 811 (retained member, §7.3 row 6); payload 803 (`EMBEDDED_ENTITLEMENT_PAYLOAD`, §7.5) | as attributed | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-3 | Payload ≡ standalone rendered entitlement file | byte-equal, ≈`3a2c93d0` | L432 | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-4 | `parsed(S8) == parsed(payload)`; key closure | True; exactly the 3 permitted keys | L441, §9.6 | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-5 | Payload binding to special slot −5 | transitively true (payload = blob[8:]; blob ≡ −5) | L442 | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-6 | Claimed payload→S8 transformation | exactly reproduces: +1 URL, −36 (18 runs), −1 rstrip, +1 newline | L445-449 | CONFIRMED | POSITIVE_CONFIRMATION |
| S8-7 | Transformation classified `NON_LOAD_BEARING` | required by §7.5 L436-437 ("derived at N5 from the retained payload"), §7.4 Class I ("re-derivation of S8 from the retained payload"), §13.2 row 22 ("re-derive S8 from the retained payload", no `codesign`) | non-load-bearing | FALSIFIED | MATERIAL_BLOCKER |
| PR-1 | Sum of byte-exact members 1–7 | 264342 | L395 | CONFIRMED | POSITIVE_CONFIRMATION |
| PR-2 | Second total incl. `identity.json` | 264342+759=265101 arithmetic; manifest absent from fixture, so 759 B / 17 fields / 70154 B not re-derivable | L396 | NOT_OBSERVED | NON_BLOCKING |
| PR-3 | L407-409 "denominator and occurrence count … recorded in the run ledger" | neither 8,011,923 nor 206 appears in `ledger.md` | recorded in ledger | FALSIFIED | NON_BLOCKING |
| PR-4 | Same two figures "at this base" | exact at `edfbd67` (674 blobs / 8011923 B; 206 files); at freeze `01d4794` 680 blobs / 8300425 B; 209 files | one declared base | PARTIAL | NON_BLOCKING |
| PR-5 | "≈ 69 KB at zlib level 6" | measured 69704 B for members 1–7 | ≈69 KB | CONFIRMED | POSITIVE_CONFIRMATION |
| PR-6 | `CodeResources` files/files2 empty (L480) | `{}` / `{}` | empty | CONFIRMED | POSITIVE_CONFIRMATION |
| TB-1 | Bundle id + team id re-readable from retained CodeDirectory | identifierOffset 88, 56-char dotted identifier; teamOffset 145, 10-char value present (values not recorded) | Class I inclusion (L424) | CONFIRMED | POSITIVE_CONFIRMATION |
| TB-2 | Class II overclaim check (Requirements/CMS/reconstructability) | no Class II member is claimed reconstructable; elided bytes are absent from every retained byte | no overclaim | CONFIRMED | POSITIVE_CONFIRMATION |
| TB-3 | L476 "carries **no** … team identifier" | contradicted by L781-790 (identifier structurally inside the retained `CodeDirectory`; "no team identifier retained anywhere" declared false) and by measurement | narrower §11.4 rule | FALSIFIED | MATERIAL_BLOCKER |
| IDW-1 | No universal "re-sign invariant" claim | L454-457 explicitly forbids the phrase; narrower `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` | as stated | CONFIRMED | POSITIVE_CONFIRMATION |
| IDW-2 | Changed CodeDirectory input may change digest | stated L456-457 | required | CONFIRMED | POSITIVE_CONFIRMATION |
| IDW-3 | CMS digest not a stable identity term | L467-469 and L778 | required | CONFIRMED | POSITIVE_CONFIRMATION |
| IDW-4 | Repository-object vs code-signing identity never conflated | L464-469 separates them | required | CONFIRMED | POSITIVE_CONFIRMATION |
| IDW-5 | L13 "CDHash-anchored" vs L458 `sha256(CodeDirectory)` | label is the architecture-authority name; identity defined as the full digest, whereas a conventional cdhash is truncated | terminology consistency | PARTIAL | NON_BLOCKING |
| SB-1 | P10: commit `B` alone; no caller/`S3` path selects it | L324, §7.1 L361-368, `I-9`; §13.3 confirms today's `--app` channel | as stated | CONFIRMED | POSITIVE_CONFIRMATION |
| SB-2 | `N4b` is `N4a`'s terminal act before launch/retry/extraction/measurement/walk | L184 and L372-373 | as stated | CONFIRMED | POSITIVE_CONFIRMATION |
| SB-3 | L286-288 / L465-467 "the seal manifest records `B`'s tree SHA and every member blob id" | §7.3 row 8 `identity.json` field set omits both; a member of `B`'s own tree cannot carry `B`'s tree SHA (hash fixed point — the same argument §3.1 L127-129 uses for `B`'s SHA); no other declared home | realizable declared home | FALSIFIED | MATERIAL_BLOCKER |
| N8-1 | Every `MACHINE_REQUIRES_TIER1` predicate named by ≥1 §13.2 row | 26/26 named; UNGUARDED = ∅ | 0 unguarded | CONFIRMED | POSITIVE_CONFIRMATION |
| N8-2 | Gate names evaluator + recording artifact | verifier role; `tier1_gate_state` in `S11` + pre-entry run-ledger record (L882-884) | as stated | CONFIRMED | POSITIVE_CONFIRMATION |
| N8-3 | Code↔predicate closure / no orphan code | 33/33 codes named; 0 orphans; 0 empty reachability | 0 | CONFIRMED | POSITIVE_CONFIRMATION |
| N8-4 | §14 counts V-8 / V-9 | V-8 expects 27 §6.2 rows (26 exist); V-9 expects 34 §12.1 rows (33 exist); §3.2/§16/ledger §5 all say 26/33 | 26 / 33 | FALSIFIED | MATERIAL_BLOCKER |
| TH-1 | Four-label discipline; all §6.2 rows classified | 26/26 rows `MACHINE_REQUIRES_TIER1` | one of four labels | CONFIRMED | POSITIVE_CONFIRMATION |
| TH-2 | `MACHINE_AVAILABLE_NOW` "no members at this base" (L306/L342-347) | §14 `V-26` is labelled `MACHINE_AVAILABLE_NOW` with its subject files existing (L1009) | class empty | FALSIFIED | NON_BLOCKING |
| TH-3 | L347 "none is described as enforced anywhere in this document" | L785 "what `P16` enforces" describes a `MACHINE_REQUIRES_TIER1` predicate as enforcing | no such description | FALSIFIED | NON_BLOCKING |
| TH-4 | V-9 note "one code contains digits" | no §12.1 code token contains a digit | accurate note | FALSIFIED | NON_BLOCKING |
| TS-1 | `derive_target_safety_state` has no inventory parameter | signature :398-400 confirms; only digest *shape* tested :446-448 | L943-945 | CONFIRMED | POSITIVE_CONFIRMATION |
| TS-2 | C07 consumed offline, default `NOT_OBSERVED`/`SIGNED_BUNDLE_NOT_PRESENT` | `target-safety-validate.py:122-152`, `:261`, `:125-126` | L946-948 | CONFIRMED | POSITIVE_CONFIRMATION |
| TS-3 | Impossibility of option (A); removal of `TARGET_SAFETY_NOT_VALIDATED` correct | an offline attempt cannot bind a digest of an inventory created at `N4b`; every-status-`PASS` gate :428 makes `VALIDATED` unreachable | removal correct | CONFIRMED | POSITIVE_CONFIRMATION |
| TS-4 | Deferral names contract, subject, re-entry trigger | C² rev-6 §11.5 / `C15` blob `f0d070f6…`; `VALIDATED`/`STALE`/`NOT_OBSERVED` + `target_safety_validation_ref`; trigger L962-965 | as required | CONFIRMED | POSITIVE_CONFIRMATION |
| TS-5 | No orphan failure code remains | `TARGET_SAFETY_NOT_VALIDATED` absent from §12.1; only explanatory mentions L47/L349/L855/L936 | none | CONFIRMED | POSITIVE_CONFIRMATION |
| TS-6 | §13.3 measured gap claims | all reproduced (controller :544, verifier arg surface, stub :453, builder :11/:23) | as stated | CONFIRMED | POSITIVE_CONFIRMATION |
| OC-1 | No tamper-proof owner attestation | L53, L704-708 refuse it explicitly | refused | CONFIRMED | POSITIVE_CONFIRMATION |
| OC-2 | No "trustworthy because separate" shape | L710-712 forbids the paraphrase; L711 conditions trust on `P10`/`P15`/`P22` | forbidden | CONFIRMED | POSITIVE_CONFIRMATION |
| OC-3 | "the signature protects the bundle" | L481 declares it false; `CodeResources` empty verified | declared false | CONFIRMED | POSITIVE_CONFIRMATION |
| PV-1 | L93-94 "`grep -rn GENERATION_SCOPED_ONLY .` returns no hits at this base" | 14 hits, incl. `ledger.md` L37/L51 and the spec's own L85/L93/L594 | 0 hits | FALSIFIED | MATERIAL_BLOCKER |

---

## 4. Adjudication 1 — owner-ruling provenance

**Applied rulings live only in `ledger.md` §2 (L43-51): `OD-1(a)`, `OD-4`, `OD-6`, `OD-8`, `OD-9`, `OD-C1`, `OPEN-B2 = GENERATION_SCOPED_ONLY`; `COORDINATOR_STATE.md` still records `OD-1`…`OD-9` undecided (L102: "owner decisions `OD-1`…`OD-9` remain undecided — none is taken, decided or pre-empted here").**

| Observation | Bearing |
|---|---|
| `COORDINATOR_STATE.md:102` verified as quoted | The spec's §2 disclosure (L91-93) about the formal state surface is **accurate** |
| Spec L94-95's own rule: "A revision of this specification must not cite an owner ruling whose only home is prose" | The applied rulings' only home **is** a coordinator-authored prose table (ledger §2); the spec violates its own prohibition |
| §9.1's normative home `docs/gates/gate0/rulings/<RULING_ID>.md` does not exist at this base, and none of the applied rulings is in the §9.1 tuple form (`authority_ref, repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id`) | The rulings that decide B1's retention branch, the A′ scope, and the absence of a Tier-0 generation path are not representable in the home the spec declares normative |
| L93's supporting `MEASURED` claim (0 grep hits) is false — 14 hits | The disclosure's own evidence is falsified (PV-1); the ledger makes the same false claim at L37 while itself containing the token |
| Ledger cross-references "spec §2.3" (L55, L56, L122); the spec has no §2.3 (only §2, headings at L61) | Dangling reference in the declared durable home |

**Adjudication: MATERIAL.** The provenance disclosure is directionally honest and no laundering occurred (the spec claims no `PASS`, is explicitly a draft, and states the gap). But (i) its supporting measurement is false, (ii) the applied rulings are unreachable in the normative ruling home, and (iii) the spec's own rule against prose-only rulings is thereby broken by the rulings the spec applies. Because `OD-1(a)`, `OD-9` and `OD-6` are load-bearing for the retention branch, the projection scope and the gate, this is an authority defect, not cosmetic. Curable only by recording the rulings in the governing state surface (or marking the §2 table provisional and non-normative and removing the false grep claim).

---

## 5. Adjudication 2 — line-budget exception (1099 vs 600–900, ledger §6.1)

| Claim in `ledger.md` §6.1 (L192-202) | Measurement |
|---|---|
| "The frozen revision-2 candidate is **1099 lines**" | 1099 — true |
| "the load-bearing content is six machine-readable tables" (40+9+28+33+25+29 = 164 rows) | 164 rows — true; but table lines total 333 (~308 content rows, 25 separators) |
| "All prose was reduced to the minimum that keeps each table interpretable" | other prose = **517 lines**, ≈1.6× table content; headings 63 |
| "187 lines are blank separators" | **186** blank lines |

**Adjudication: exception RECORDED but NOT SUSTAINED as written.** The structural cause is real and the six tables are genuinely the closure surface required by the `P-MB` groups, so an exception is defensible in principle. But the quantitative justification does not support the overage: the document is **913 non-blank lines**, still above the 900 upper bound with every blank line removed, and prose (517) is larger than table content (~308). "Prose reduced to the minimum" is therefore an unsupported record claim, and the blank-line figure is off by one. This is a record/process defect (P-MB-18 class), not an architectural one; a tightened §1/§2/§7/§9/§11/§15 prose pass could meet the budget without touching any closure table.

---

## 6. `NOT_OBSERVED` register

- **No build, sign, `codesign` invocation or mutation, `swift build`, live probe, network/provider call, model download, dependency install, or nested delegation was performed.** All tooling was read-only (`find`, `stat`, `od`, `git cat-file/ls-tree/grep/status`, inline `python3` byte parsing; no file written other than this memo).
- `identity.json`: does not exist in the fixture → its 759-byte / 17-field figures and the 70,154-byte compressed total (L396) are not independently re-derivable.
- CMS blob bytes, CMS `signingTime`, certificate chain, leaf common name, email address: elided at seal time and absent from all retained bytes → `NOT_OBSERVED` by design; deliberately not transcribed.
- Requirements (designated-requirement) expression: elided → `NOT_OBSERVED`.
- Team identifier: observed only as a **boolean/shape** fact (teamOffset present, 10-byte value); the value is not recorded here or anywhere in this memo.
- Bundle identifier value: not recorded (shape only).
- Commit `B`, `identity.json`, `S8`/`S10`/`S11`/`S12`/`S13`, `docs/gates/gate0/rulings/`: do not exist at this base.
- Every predicate `P1`…`P26` and every §13.2 row: **not executed**; no runtime result is claimed, and no `PASS` is asserted for any predicate, generation, or gate.
- The original execution context of the L93 grep claim: `NOT_OBSERVED`; only the frozen-base state was measured (14 hits).
- Whether a second independent fixture would reproduce the payload→`S8` transformation: `NOT_OBSERVED` (one fixture only, as the document itself limits).

---

## 7. Verdict

`CR3_BLOCKED`

Exact blocking conditions (all re-derived, none remediated by this lane):

1. `TB-3` / L476 — the retained projection is claimed to carry no team identifier, contradicting L781-790 and the measured retained `CodeDirectory` (teamOffset present).
2. `SB-3` / L286-288, L465-467 — `B`'s tree SHA and every member blob id are assigned to "the seal manifest", but `identity.json` (§7.3 row 8, L394) omits both and a member of `B`'s own tree cannot carry `B`'s tree SHA (hash fixed point); no declared home exists.
3. `S8-7` / L445-452 — the payload→`S8` transformation is classified `NON_LOAD_BEARING` while §7.5 L436-437, §7.4 Class I and §13.2 row 22 all require deriving `S8` from the retained payload (and forbidding `codesign` re-execution); it is load-bearing and unfrozen.
4. `PV-1` / L93-94 (and `ledger.md` L37) — the claim that `grep -rn GENERATION_SCOPED_ONLY .` returns no hits is false (14 hits), and is self-refuting in both files that make it.
5. `N8-4` / L991-992 — `V-8` expects 27 §6.2 rows (26 exist) and `V-9` expects 34 §12.1 rows (33 exist); two declared `DOCUMENT_CHECK`s are falsified against the document's own tables.
6. `FX-4` / L406 — "the superblob ends exactly at EOF" is false (superblob ends at 266,640; 13,216 zero-pad bytes precede EOF).
7. `FX-7` / L390 — the retained superblob index is described as carrying each blob's length; measured, it carries only `(type, offset)` 8-byte entries.
8. Adjudication 1 — the applied owner rulings remain reachable only as coordinator-authored prose in `ledger.md` §2, the spec's own no-prose-ruling rule is thereby broken, and the disclosure's supporting measurement is false.
9. Adjudication 2 — the line-budget justification is not sustained as written (913 non-blank lines; 517 prose vs ~308 table-content lines; "187 blank" measured 186).

Non-blocking residuals to fold into a single remediation pass: `PR-2`, `PR-3`, `PR-4`, `IDW-5`, `TH-2`, `TH-3`, `TH-4`, plus `ledger.md`'s dangling "spec §2.3" reference and its off-by-one blank-line figure.
