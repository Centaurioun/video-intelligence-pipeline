# Reviewer E — Independent Adversarial Review

- **Run:** `2026-10-25-g1-2-3-provisional-tokenizer-contract`
- **Reviewer:** `reviewer-e` (independent; did not author the document under review)
- **Base / `origin/main` SHA:** `7b72e2b35716d4877d937c1eaff57cc160bc9c15`
- **Worktree:** `.agents/worktrees/docs/siglip2-provisional-tokenizer-contract-20261025`
- **Document under review:** `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md` (565 lines)
- **Supporting lane evidence:** `lanes/lane-a-authority-and-adr.md`, `lanes/lane-b-design-docs.md`, `lanes/lane-c-code-surface.md`, `lanes/lane-d-tokenizer-forensics.md`
- **Open at review time:** `docs/agent-runs/2026-10-25-g1-2-3-provisional-tokenizer-contract/` is untracked; the contract itself is untracked at the base SHA.

## Prohibited operations observed (self-attested, no exception taken)

No download, no authentic model-asset inspection (no read/list/hash under `~/.codex/model-acquisition` or any model bundle), no model load, no inference, no provider call, no protected-media access, no authentic runtime implementation, no network use. No tracked-tree write; the only write is this file. No file in the contract, the lanes, or the migration pack was modified.

---

## 1. Over-claim audit (line by line)

**Result: no sentence asserts an authentic tokenizer family, vocabulary size, BOS/EOS id, padding side, max length, attention-mask rule, pooling rule, normalization point, projection behavior, model identity, or runtime eligibility.** Gate B is preserved where asserted (`:20`, `:22`), the native Task-4/5 exception stays `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` (`:22`, §11 B-2 `:467`), and the document explicitly refuses a WBS checkbox flip (§13 `:495`, `:501`, `:502`). §15.1 (`:540-553`) is a correct non-claim list and matches the actual content.

Four over-claims of mechanism, and two completion-flavored phrases, survive:

| # | Contract line | Problem |
|---|---|---|
| O-1 | `:131` (S3.3 pooling row, V1 cell) | `VERIFIED_SOURCE_FACT (source only): pooler_output is taken from the model output (...), with **non-mean reduction performed library-side** and not re-implemented in this repository`. `siglip_local.py:81` proves only that `pooler_output` is read; it does **not** prove the reduction is "non-mean". The claim asserts external-library reduction semantics that no lane records (lane B item 9: "no record states pooling ... as facts"; lane C S6: token pooling `ABSENT`). It directly contradicts S15.1 (`:548`: "does not claim ... any pooling reduction"). |
| O-2 | `:247` (S5.1 U-1, V1 bullet) | "`spiece.model` is present and is **the only tokenizer asset in the V1 digest tuple** (`model_space.py:40-47`)". False: `model_space.py:40-47` is `("config.json","preprocessor_config.json","tokenizer.json","tokenizer_config.json","special_tokens_map.json","spiece.model")` — it names `tokenizer.json`, `tokenizer_config.json` and `special_tokens_map.json` inside the same tuple. Contradicts the contract's own `:58` and lane C S1. |
| O-3 | `:55` (S1.3, first bullet) | "Zero non-doc Python occurrences of ... `special_tokens` ..." is false as written: the literal substring occurs four times (`model_space.py:45`; `tests/test_model_space.py:130`; `tests/conftest.py:140`; `tests/test_local_model.py:25`), all as the filename `special_tokens_map.json`. The intended claim ("no special-token *semantics* code") is true and is stated correctly two bullets later at `:58`, so the sentence is both inaccurate and internally redundant. |
| O-4 | `:119` (S3.2 padding-side row, V1 cell) | "`padding="max_length"` applied ... **with side defaulted by the library**". No lane records either the defaulting or which side results; lane B records padding side as `NOT_RECORDED`, lane C as `ABSENT`. Inference presented as source fact. |
| O-5 | `:501` (S13 item 5) | "It is **now done** at documentation level" in the same bullet that refuses to create a sub-item. Intent is clear, but "done" is completion-flavored beside a deliberately unchecked WBS bullet; prefer "documented, not discharged". |
| O-6 | `:131`/`:144-149` consistency | The S3.3/S3.4 "required authentic evidence" column says pooling semantics must be "confirmed numerically", while S10.2 item 4 forbids a forward pass — see D-03, which is a claim-scope conflict rather than a plain over-claim. |

No other over-claim was found; in particular the document does **not** upgrade `256000` beyond `OFFICIAL_EXTERNAL` (`:104`, `:183`, `:88-90`), does **not** adopt `49406/49407` (`:115-116`, `:252`, `:554`), and does **not** assert V2 runtime eligibility (`:552`, `:20`).

### Gate B / native-exception / WBS language that is correct

- `:20` — "does not clear, weaken or supersede Gate B's `NO_GO_BLOCKED` state".
- `:22` — native Task-4/5 exception `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`.
- `:23` — "no WBS checkbox in this document flips".
- `:462-475` (S11) — B-1..B-10 keep Gate B, the exception, the contract, adapter/CLI, `03:154`, acquisition, benchmark, warning, schema and contradictions blocked. B-5's `03_V1_BASELINE_SNAPSHOT.md:154` "`BLOCKED` (unchanged)" is correct; that line does end "remains `BLOCKED` pending permitted evidence".
- `:493-502` (S13) — recommendation 1 keeps `WBS:152` unchecked with its `PARTIAL source-only seam` wording; recommendation 2 adds a reference only; recommendation 5 refuses a new checkbox. Consistent with `WBS:354`.

---

## 2. Citation verification

**Method.** Two pools were extracted mechanically and each cited location was opened with `sed`/`grep`: (a) full-path citations with `:NN`/`:NN-NN`; (b) short-form migration citations (`NN:line`, `plan:`, `design spec:`, `ADR-0002:`, `WBS:`, `disposition/README.md:`, `owner-review-packet.md:`). Basenames were resolved to their unique tree location (`docs/migrations/siglip2-post-completion/` for `NN_*`; `experiments/persistent_local_index/` for `model_profile.py`/`model_space.py`/`embedding.py`; `src/gate0/adapters/siglip_local.py`; `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/` for `owner-review-packet.md`). Duplicate targets were de-duplicated before content comparison.

**Pool sizes.** 156 short-form citation units → 92 unique `(file, range)` targets. 55 full-path citation units → 49 unique targets. Every one of the 141 unique targets resolves to an existing file and is within bounds at the base SHA (no missing files, no out-of-range line numbers).

**Sampled for content:** 68 distinct cited locations content-verified (requirement was >= 40).

| Outcome | Count |
|---|---|
| CONFIRMED | 66 |
| OFF-BY-N | 1 |
| WRONG-TARGET | 1 |
| ABSENT (line citation) | 0 |
| ABSENT (whole-file reference) | 1 |

### Failures

1. **OFF-BY-N — contract `:425` (S10.1 M-1).** Cites `` `10:84-89`: mutable branch labels must fail closed ``. `docs/migrations/siglip2-post-completion/10_TARGET_MODEL_PROFILE_DESIGN.md:84-89` covers the two model ids (`google/siglip2-base-patch16-224`, `google/siglip2-so400m-patch14-384`) and the heading ``### `frozen_revision`, `weights_sha256`, `processor_digest` ``; the fail-closed sentence is at **`10:93`** ("A runtime profile containing `NOT_OBSERVED`, empty values, or mutable branch labels such as `main` must fail closed."). Fix target to `10:93` (or `10:87-93`).
2. **WRONG-TARGET — contract `:298` (S6, X11).** Cites `` `21:200-204` vs `18:140-141` `` and attributes the string `PASS_RETAIN_DESIGN_RECOMMENDATION` to `18:140-141`. `18_STALENESS_AND_REVERIFY_REGISTER.md` is 141 lines; the label **does not appear anywhere in that file**. Its actual sources are `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/owner-review-packet.md:73` and `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/task0-gate-matrix.json:436`. `18:141` does support the second half of the row (F07 `PASS_CURRENT_RUNTIME_RECEIPT_ONLY`; "tokenizer semantic uncertainty and the overall `NO_GO_BLOCKED` disposition remain"). The defect is inherited from `lanes/lane-b-design-docs.md:163`, which makes the same wrong-target claim — so the contract propagated a lane-citation error instead of catching it. Fix: cite `owner-review-packet.md:73` for the label and keep `18:141` only for the remainder.
3. **ABSENT (file) — contract `:561` (S15.2) and `:534` (S14.5).** Cite `docs/agent-runs/2026-10-25-g1-2-3-provisional-tokenizer-contract/SIX_CYCLE_LEDGER.md`. At review time that directory contains only `README.md`, `lanes/` and `review/`; the ledger does not exist. (The similarly named file in the *draft-193 disposition* run does exist, so `:524` is fine.) A verification record may not point at a file that is not there; author it before the contract is accepted or drop the bullet.
4. **Not counted as a defect, but weak:** M-11 cites `05:144-149` where the block heading `unresolved_until_authorized_acquisition:` is at `05:140` and `image_preprocessing_digest` is at `:144`. Content is present at/near the cited range, so CONFIRMED, but `05:140-149` is the precise target.

### Confirmed load-bearing citations (spot list, all verified verbatim at base)

`ADR-0002:136-144` incompatible SigLIP1/SigLIP2 spaces (`:142`); `ADR-0002:493/:495/:497` Amendment 1 PROPOSED; `ADR-0002:519/:521/:529/:531` Amendment 2 adopted-but-not-authorized, synthetic-only, `NO_GO_BLOCKED`; `ADR-0002:535-537/:543` native exception; `ADR-0002:380-402` benchmark blocked; `ADR-0003:53-57` DISABLED status; `ADR-0003:84-98` retained protections; `WBS:141` Gate B `NO_GO_BLOCKED`; `WBS:150-156` G1.2.3/G1.2.4 unchecked with `PARTIAL` wording; `WBS:160` G1.3.1 unchecked; `WBS:354` checkmark policy; `26:32`/`26:40` `NO_GO_BLOCKED`; `01_CURRENT_STATE_AND_HANDOFF.md:3` Task 0 blocked; `INDEX:53` plan "requires owner review"; `DECISION_MATRIX.md:29` D-2 status "`READY` only as a clearly provisional, non-executable statement" (quoted correctly at `:26`); `disposition/README.md:165` net-authority finding; `05:65-72` `normalization: INTENDED_L2_REQUIRES_MIGRATION_DESIGN_CONFIRMATION`; `05:73-78`/`05:32-35`/`05:121`; `05:140-149` unresolved field list; `04:123` and `04:118-129` 256000/1152; `04:163-174` unknown loader; `20:54` shorthand insufficiency; `20:83`/`20:116`/`21:63`/`21:95`/`21:175` 256000; `20:171-182` evidence hierarchy; `20:200` refreshed targets; `20:202` 32000 class default; `21:127-130,195` mean/std/rescale; `21:167` doc default not checkpoint-specific; `21:200-204` `v1_token_warning_explained: false`; `12:15` SO400M planning pin + checkpoint SHA; `12:17` embedding-row size unobserved; `12:90` "differs appropriately"; `03:16` processor digest; `03:58-59` spiece.model in processor assets; `03:152` V1 revision/weights/processor digests + semantic-space ID; `03:154` `BLOCKED`; `11:15` revision/digest/space; `13:53-63` tokenizer.model for V2; `design spec:112`/`:114` (the only in-repo `0..31999` record and the `final-sequence-position pooling` verification target); `design spec:184` companion handoff filename; `plan:26` SO400M pin; `plan:120`/`:128`/`:131`/`:162`/`:188`; `model_space.py:34-36`, `:40-47`, `:95-123`, `:126-131`; `model_profile.py:5-7`, `:16-26`, `:32-37`, `:38-42`, `:45-66`; `siglip_local.py:58`, `:61-66`, `:81`, `:115`, `:123`, `:125`; `embedding.py:32`, `:112-119`, `:139-149`, `:239-261`; `siglip2_native.py:39-48`, `:41`, `:137-139`, `:200-203`, `:223-226`.

**Fresh independent checks that corroborate the document's code claims:** non-doc Python grep → `AutoTokenizer` 0, `SiglipTokenizer` 0, `tokenize(` 0, `convert_tokens_to_ids` 0, `vocab_size` 0, `bos_token` 0, `eos_token` 0, `pad_token` 0, `AutoProcessor` 0, `attention_mask` 0, no `max_length=<int>`, no `truncation=` argument; the only `max_length`/`truncation` hits are the `padding="max_length"` strings and an unrelated `src/gate0/media/proc.py:8` docstring. `git log --reverse -S "49406" -- docs/` → earliest is `e67a6ede9` (2026-10-09), matching S4's "no earlier record exists". The 68 cited files all exist at base and match the claimed provenance.

---

## 3. Coverage audit

| Required coverage item | Where | Assessment |
|---|---|---|
| V1/V2 distinction | S1.2 `:42-49` | COVERED. Includes `ADR-0002:136-144` space incompatibility, V1 `padding=max_length`/`pooler_output`/768-D/L2/processor digest, `10:95-99` "do not copy the V1 processor tuple", `spiece.model` vs `tokenizer.model`, and "V1 tokenizer fields entirely unrecorded". |
| `0..31999` vs `256000` investigation | S4 `:169-235` | COVERED and correctly non-resolving: single in-repo origin (`design spec:112`), commit provenance, 15 restatements, arithmetic table, four incompatible status records, four-way profile attribution, H1–H7 labelled as hypotheses. No causal claim is made. |
| Six named unresolved questions | S5 `:239-278` | COVERED: U-1 family/revision, U-2 BOS/EOS, U-3 padding+mask, U-4 pooling/normalization/projection, U-5 processor image-text compatibility, U-6 Base vs SO400M identity. Each has a "closes on" metadata item. Defect in the U-1 V1 bullet (O-2/D-02). |
| Field-by-field evidence matrix | S3 `:94-165` | COVERED with five columns, four-label vocabulary, and a per-profile verdict. Gaps: `MATCHED_RECORD` never used in any cell (D-08); V1 tokenizer asset cell understates V1 assets (D-02); no resolution key for short-form citations (D-15). |
| Fail-closed expectations | S9 `:356-413` | COVERED, FC-01..FC-26 across five tables + disposition rule. Testability gaps in S5 below. |
| Exact metadata + permitted asset evidence | S10 `:417-458` | COVERED: M-1..M-12, a seven-file permitted list, five read requirements, and an explicit "not sufficient" list. Internal conflict on numeric confirmation (D-03). |
| Online docs are not verification | S2.2 `:88-90`, S10.3 `:452-458` | COVERED: `OFFICIAL_EXTERNAL` never upgraded; mutable `main` pages; public docs, V1 analogy, passing numeric test, synthetic session and the document itself all inadmissible. |
| Gate B + native exception preserved | S0 `:20-23`, S11 `:462-475`, S13 `:493-502`, S15.1 `:552` | COVERED. |
| Comparison against existing architecture | S1.3, S3.3, S3.5, S7 A-7/A-10, S7 hazard | PARTIAL GAP (D-14): the V1 pipeline (`SiglipProcessor` → `SiglipModel` → `pooler_output` → post-hoc L2 → 768-D) is described in pieces, but there is no single architecture-comparison subsection that puts the V1 path and the candidate V2 path side by side. A future implementer must reconstruct the baseline from four scattered places. |
| V1 tokenizer-asset inventory | S3.1 `:103` | GAP (part of D-02): S3.1's V1 cell is "`spiece.model` present"; lane D records the V1 bundle also carrying `tokenizer.json` (2 399 357 bytes, sha `c6e405cb…`) and `spiece.model` (798 330 bytes, sha `1e5036be…`) as hashed, read-only assets. The matrix should say "V1 enumeration incomplete/unrecorded" rather than implying a single-asset tuple. |
| Warning status contradiction | S4 `:201-210` | COVERED; four records, surviving position `12:17`, no "explained" claim. |

No required item is entirely missing; the two substantive gaps are the architecture-comparison subsection (D-14) and the V1 tokenizer-asset understatement (D-02).

---

## 4. Consistency audit against the four lane files

**Claims the lanes do not support**

1. `:131` "non-mean reduction performed library-side". Lane C classifies explicit mean/mask token pooling as `ABSENT` and V1 pooling as "source-only `pooler_output`"; lane B item 9 states no record states a pooling reduction as fact. Unsupported by A, B, C and D.
2. `:247` "only tokenizer asset in the V1 digest tuple". Directly contradicted by lane C S1 (`PROCESSOR_ASSETS:40-47` six filenames) and by lane D (V1 hashed `tokenizer.json` + `spiece.model`).
3. `:55` "zero occurrences of `special_tokens`". Lane C S4.2 makes the identical claim, so the contract is consistent with its lane — but the lane is factually wrong (four `special_tokens_map.json` occurrences). A reviewer obligation is to correct the lane-derived claim, not to inherit it.
4. `:119` "side defaulted by the library". No lane supports defaulting or resulting side; both B and C record the value as unrecorded/absent.
5. `:561` ledger as verification record: no lane references a six-cycle ledger; the file is absent.

**Load-bearing lane findings the contract omits**

6. **Token-pooling naming collision** (lane C S4.2 warning): `src/gate0/arms/semantic.py:26,127` uses `pooling: str` = `"MEAN_TARGET_SLOTS"`, an enum pinned at `schemas/gate0/run_manifest.json:865-867`. This is *temporal* pooling of target-tick frame embeddings, not text-token pooling. The contract's "Mean pooling / attention-mask mean — `ABSENT` in repository source" (`:133`) is true for token pooling but will collide with a future `grep pooling`; the caveat should be stated so no one cites `MEAN_TARGET_SLOTS` as tokenizer evidence (D-10).
7. **Lane B item (8)** — the V1 `spiece.model` vs V2 `tokenizer.model` relationship — is covered in U-1/A-1/S14.1, fine. **Lane B item (7)** SO400M Base-copying is covered at `:163`, `:271-274`. **Lane D H1–H7** are carried as hypotheses, good. **Lane A C-1..C-5** are referenced by name only (`:303`, `:475`); C-3 (T9-SYN adoption mismatch) is never described, so the reader must open lane A to learn what B-10 contains. Acceptable by-reference, but the contract should say in one line what each C-id is.
8. The contract correctly inherits lane D's arithmetic (out by 17 407/17 408 under 0..31999; in range with margins 206 593/206 592 under 256000) and lane D's "two numbers cannot describe the same tokenizer object/moment" framing, without converting them into a cause — consistent with `12:17`.
9. The contract does **not** repeat lane B S3.5's warning that there is "no reference implementation pinned" except through `design spec:184`/`plan:120`; it appears only in S5/U-5 implicitly. Low priority.

No lane finding is misrepresented in a way that inflates authority; the two consistency defects that matter are the inherited wrong-target (D-05) and the omitted pooling-collision caveat (D-10).

---

## 5. Testability audit (FC-01..FC-26)

**Verdict: 21/26 rows are deterministic enough for a future implementer to write a test today; 5 are not independently writable because the numeric/structural envelope they assert against is itself unresolved.**

Deterministic today (requirement + refusal code + a fixed observable): **FC-01, FC-02, FC-03, FC-04, FC-05, FC-06, FC-07, FC-08, FC-09, FC-11, FC-12, FC-13, FC-14, FC-17, FC-18, FC-19, FC-20, FC-22, FC-23, FC-24, FC-25.**

| Row | Problem |
|---|---|
| FC-10 `:383` | Asserts shape `(batch, L)` "with recorded `L`", but effective `max_length` is `NOT_RECORDED_IN_CURRENT_VIP_CONTRACT` / `OFFICIAL_EXTERNAL` (`:121`). `L` comes from M-5, so the test is only writable once M-5 is collected; as written it is a parameterised skeleton. |
| FC-15 `:393` | "within a **recorded tolerance**" — tolerance has no value, no units, no selection rule. Equality under batching is a real invariant, but a test author must invent the tolerance, which recreates the "provisional becomes constant" risk the document forbids. |
| FC-16 `:394` | "Pooling reduction matches the **pinned** reduction (not token-mean unless proven)" is circular: the pinned reduction is M-6, which is unresolved. "Unless proven" is unfalsifiable as phrased — the test cannot distinguish "pinned reduction" from "not pinned". |
| FC-21 `:404` | Requires image preprocessing params to "equal the frozen processor values", but for SO400M every such value is Base-copied with no SO400M receipt (`:146-147`, `:163`). The SO400M arm of the test has no expected values at all. |
| FC-26 `:409` | "carries **every observed value**" is an unbounded set and no receipt schema/field list is defined (M-12 is "acceptance receipt" without a schema). Deterministic only if M-12 gains an explicit required-field list; otherwise "incomplete" is unarguable. |

Additional observations: FC-06 and FC-10 reuse plan test names (`plan:128`, `:37`) — names exist, tests do not; the contract says so at `:358`. FC-22 ("share the frozen revision") is writable as a digest-equality check but is vacuous until a revision is adopted (B-6), so it can only be written as a negative/skeleton test. The S9.6 disposition rule (`:411-413`) is deterministic and correct. **Recommendation:** FC-10/15/16/21/26 should each state "expected value supplied by metadata item M-x" explicitly, so the row is testable the moment the metadata exists, rather than leaving a free variable inside the assertion.

---

## 6. Verdict

**ACCEPT_WITH_REQUIRED_FIXES.**

The document delivers the required shape: explicit `PROVISIONAL / NON_EXECUTABLE / NOT_AUTHORIZED_FOR_EXECUTION` framing (`:3`), preserved Gate B and native-exception states, no WBS flip, no authentic-evidence claim, a real evidence matrix, the four-way warning contradiction, and a fail-closed specification. It is not rejected. But it carries two factual errors about the repository's own tokenizer assets (`:247`, `:55`/`:58`), one unevidenced reduction-semantics claim (`:131`), one internal contradiction over whether numeric confirmation is permitted (`M-6` vs `10.2(4)`), one wrong-target citation, one off-by-N citation, and it points its verification record at a file that does not exist. Those must be fixed before the document is treated as the provisional planning statement.

### Numbered defect list

| # | Severity | Section / line | Defect | Required action |
|---|---|---|---|---|
| D-01 | **MAJOR** | S3.3 `:131` (also conflicts with S15.1 `:548`) | "non-mean reduction performed library-side" is unevidenced external-library reduction semantics and contradicts the document's own pooling non-claim. | Delete "with non-mean reduction performed library-side"; either state only "`pooler_output` is read; the reduction is library-internal and `NOT_RECORDED`/`NOT_OBSERVED`", or add a lane citation proving a non-mean reduction. |
| D-02 | **MAJOR** | S5.1 `:247` (also S3.1 `:103`) | "`spiece.model` ... is the only tokenizer asset in the V1 digest tuple" is false: `model_space.py:40-47` also names `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`; contradicts `:58`. | Rewrite the V1 bullet to "the tuple is `model_space.py:40-47`; `spiece.model` is present and unrecorded as the consumed file; the V1 tokenizer class is not a contract field"; mirror in S3.1's V1 cell. |
| D-03 | **MAJOR** | S10.1 M-6 `:430` vs S10.2 item 4 `:449` | M-6 requires pooling semantics "confirmed numerically", while item 4 says no forward pass, no device tensor and no inference "to obtain any of M-1..M-12 beyond what the item itself requires". The clause is unresolvable: literal reading makes M-6 uncollectable; permissive reading contradicts P-10 (`:352`) and S15.1 (`:548`). | Decide one rule and state it once: either exclude M-6's numeric confirmation from the no-forward-pass rule with an explicit scope (e.g. "M-6 may be confirmed from an upstream-stated algorithm plus a separate authorized numeric check"), or drop "confirmed numerically" from M-6 and move numeric confirmation to a later, explicitly authorized step. |
| D-04 | **MAJOR** | S1.3 `:55` vs `:58` | "Zero non-doc Python occurrences of ... `special_tokens`" is false (four `special_tokens_map.json` occurrences) and contradicts the next bullet, which lists that filename as present in code. | Narrow the claim to tokenizer API/fields ("no special-token *semantics* code") or say "zero non-doc Python occurrences of `special_tokens` **as a tokenizer API/field** (the only hits are the filename `special_tokens_map.json`, `:58`)". |
| D-05 | MINOR | S6 X11 `:298` | `18:140-141` does not contain `PASS_RETAIN_DESIGN_RECOMMENDATION` (label at `owner-review-packet.md:73` and `task0-gate-matrix.json:436`); only the F07/`NO_GO_BLOCKED` remainder is at `18:141`. Inherited from `lanes/lane-b-design-docs.md:163`. | Cite `owner-review-packet.md:73` for the disposition and `18:141` for the remainder; correct the lane if the lane is durable evidence. |
| D-06 | MINOR | S10.1 M-1 `:425` | `10:84-89` does not contain the fail-closed sentence; it is at `10:93`. | Change to `10:93`. |
| D-07 | MINOR | S3.2 `:122-123` | `truncation` `True` and `lowercasing` `True` are labelled `OFFICIAL_EXTERNAL` with no file:line, unlike every neighbouring cell. | Add `05:73-78` (and/or `20:202` where the doc default is meant) to both cells. |
| D-08 | MINOR | S3 `:76` + all matrix tables | `MATCHED_RECORD` is defined but applied to zero cells; the matrix's label vocabulary is thus incompletely used and S3.6's verdict cannot be audited against a four-label scheme. | Either apply it where two repo records genuinely agree (e.g. the 256000 cells across `04:123`/`05:121`/`20:83`/`20:116`/`21:63`/`21:95`) or say explicitly that no cell qualifies, and why. |
| D-09 | MINOR | S3.2 `:119` | "with side defaulted by the library" is inference about external defaults; contradicts lane B/C `NOT_RECORDED`/`ABSENT`. | Delete the clause; keep "padding side is `NOT_RECORDED`; the applied call passes only `padding="max_length"`". |
| D-10 | MINOR | S3.3 `:133` | "Mean pooling / attention-mask mean — `ABSENT` in repository source" omits lane C's collision warning: `src/gate0/arms/semantic.py:127` `pooling="MEAN_TARGET_SLOTS"` (`schemas/gate0/run_manifest.json:865-867`) is **temporal** pooling and must not be read as token pooling. | Add one clause to the cell or a footnote. |
| D-11 | MINOR | S15.2 `:561` (also S14.5 `:534`) | `SIX_CYCLE_LEDGER.md` is cited as part of the verification record but is absent from the run directory at base. | Create the ledger before acceptance, or remove the bullet until it exists. |
| D-12 | MINOR | S13 item 5 `:501` | "It is now done at documentation level" reads as completion beside a deliberately unchecked WBS bullet. | Reword to "documented, not discharged". |
| D-13 | MINOR | S10.2 `:442` | The permitted-file list includes `spiece.model` (V1-only) with no note, even though the V2 contract has no V2 receipt for it. | One clause: "`spiece.model` is V1-only; its inclusion is for V1 identity reconciliation, not a V2 tokenizer assumption." |
| D-14 | MINOR | S1/S3/S7 (no single site) | No explicit architecture-comparison subsection for the V1 runtime path vs candidate V2 path. | Add a short S1.4 table: V1 `SiglipProcessor`→`SiglipModel`→`pooler_output`→post-hoc L2→768-D vs V2 candidate (all `NOT_OBSERVED`). |
| D-15 | MINOR | S3 `:94-165`, S14.2 | Short-form citations (`04:123`, `05:121`, `20:83`, `plan:26`, `design spec:112`, `ADR-0002:…`, `WBS:…`) have no local resolution key near first use; a mechanical verifier cannot resolve them without S14.2. | Add a one-line "citation key" note at the start of S3 (and repeat in S9/S10). |

**Severity counts: BLOCKING 0 / MAJOR 4 / MINOR 11.** Required before acceptance-as-planning-basis: D-01 … D-07 and D-11.

---

## What this review does not authorize

- This review does **not** verify any tokenizer family, vocabulary size, BOS/EOS id, padding side, maximum length, attention-mask rule, pooling reduction, normalization point, projection behavior, or model identity. It verifies only that cited in-repository text exists at the cited location and that the document's claims about repository state are accurate.
- This review does **not** clear Gate B, does **not** move Task 0, does **not** adopt the native Task-4/5 exception, does **not** grant any authentic runtime, tokenizer-contract, adapter/CLI, acquisition, load, inference, benchmark or provider authority, and does **not** flip any WBS checkbox.
- This review inspected no model asset, loaded no model, ran no inference, made no provider call and touched no protected media. It is not authentic tokenizer evidence and cannot be cited as such.
- ACCEPT_WITH_REQUIRED_FIXES is a review disposition only; it is not owner acceptance, not a planning-basis adoption, and not a substitute for the §10 evidence set.
