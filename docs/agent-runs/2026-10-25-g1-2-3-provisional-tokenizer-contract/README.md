# G1.2.3 — Provisional SigLIP2 Tokenizer / Processor / Pooling Contract (documentation only)

- **Run id:** `2026-10-25-g1-2-3-provisional-tokenizer-contract`
- **Goal id:** `VIP-WBS-G1-2-3-PROVISIONAL-TOKENIZER-CONTRACT`
- **Status:** `PROVISIONAL_ANALYSIS — NON_EXECUTABLE — GRANTS_NO_AUTHORITY — DOCS ONLY`
- **Base / `origin/main`:** `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (verified before and after work; `git fetch --prune origin` at both boundaries)
- **Branch / worktree:** `docs/siglip2-provisional-tokenizer-contract-20261025`
- **Primary deliverable:** [`docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`](../../migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md)
- **Prohibited operations observed:** no model download, no authentic model-asset inspection, no model load, no inference, no provider call, no protected-media access, no authentic runtime implementation, no Gate promotion, no WBS edit, no merge.

## Conclusion

1. **The V2 SigLIP2 tokenizer/processor/pooling contract is unresolved, and this run makes it precisely unresolved rather than approximately unresolved.** No V2 tokenizer fact in the repository is measured. Everything is `OFFICIAL_EXTERNAL` (mutable upstream `main` config pages), prose `HISTORICAL_ASSERTION` (an external spike diagnostic that has no log, no validator and no session record in this repository), or absent entirely.
2. **The `0..31999` warning and the `256000` vocabulary record cannot both describe one tokenizer checked at one moment.** Under a 32000-entry vocabulary the recorded BOS/EOS ids `49406`/`49407` are out of range by 17407/17408; under 256000 they are ordinary in-range indices. The recorded range, the emitting tokenizer, or the recorded context must differ. **No cause is asserted**, and the warning's owning arm is itself contradictory across four records (attributed to SO400M, to V1, and to no profile).
3. **The repository has no tokenizer code at all.** Zero non-doc Python occurrences of `AutoTokenizer`/`tokenize`/`vocab_size`/`bos_token`/`eos_token`/`pad_token`/`AutoProcessor`, and **zero** `attention_mask`. Tokenization is delegated wholly to external `transformers`. `siglip2_native.py` refuses authentic sessions by construction, and no profile carries a tokenizer, vocabulary, maximum-length, special-token, pooling or mask field.
4. **V1 cannot adjudicate the warning either.** V1's vocabulary size, BOS/EOS/pad ids, tokenizer class, padding side and effective maximum length are entirely unrecorded; only digest hashes of `spiece.model`/`tokenizer.json` exist.
5. **The six required unresolved questions are specified with closure conditions**, not with answers: tokenizer family/revision per profile, BOS/EOS ids, padding and attention-mask semantics, pooling/normalization/projection, processor image–text compatibility, and Base-vs-SO400M identity differences.
6. **Gate B remains `NO_GO_BLOCKED`; the native Task-4/5 exception remains `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`;** `03_V1_BASELINE_SNAPSHOT.md:154` remains `BLOCKED`; no WBS checkbox is flipped. Ten explicit blockers (`B-1`..`B-10`) and twelve required metadata/asset items (`M-1`..`M-12`) are itemised in the contract.
7. **One new documentation defect is recorded that no prior record states as a defect:** the profile schema cannot represent the contract field set the design spec demands (`design spec:69` requires pad direction/ID, attention mask, pooling and special-token contract; `10_TARGET_MODEL_PROFILE_DESIGN.md:43-61` has a single `text_preprocessing_contract` string). This is contradiction `X06` / blocker `B-9` and it blocks a future implementation independently of the missing authentic evidence.

## Deliverable map

| Artifact | Role |
|---|---|
| `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md` | The provisional contract: evidence matrix, warning analysis, unresolved questions, contradiction register, alternatives/ambiguity table, provisional contract statement P-1..P-10, fail-closed test spec FC-01..FC-26, required metadata M-1..M-12, blockers, prerequisites, WBS recommendations, sources, non-claims |
| `lanes/lane-a-authority-and-adr.md` | Authority lane: ADR-0002 decisions/amendments with immutable refs, Gate B wording, native exception wording, PR #193/#196 dispositions, MAY/MAY-NOT envelope, entry conditions, five authority contradictions |
| `lanes/lane-b-design-docs.md` | Design-doc lane: ~100-row assertion inventory (A01–A25 V1, B01–B50 V2 Base text, C01–C12 image, D01–D18 SO400M), 14 contradictions, 11 V1/V2 conflations, per-profile candidate tables, 22 never-stated fields, fail-closed check inventory |
| `lanes/lane-c-code-surface.md` | Code lane: exact signatures, constants, profile records and refusal codes for `model_profile.py`/`siglip2_native.py`/`model_space.py`; implemented-vs-declared table; measured suite counts |
| `lanes/lane-d-tokenizer-forensics.md` | Forensics lane: provenance chain for `0..31999` and `256000`, profile attribution, range arithmetic, hypotheses H1–H7 with distinguishing evidence, per-profile unresolved-question registers |
| `review/reviewer-e-independent-review.md` | Independent adversarial review of the contract (overclaim, citation, coverage, consistency, testability, verdict) |
| `SIX_CYCLE_LEDGER.md` | Six-cycle refinement ledger for this run |

## Method

- **Preflight and isolation.** Verified `origin/main == 7b72e2b35…` and governing authority before work; created an isolated worktree from that exact base; left the pre-existing dirty checkout untouched.
- **Four disjoint read-only evidence lanes** with exclusive single-file ownership (`lane-a-authority`, `lane-b-design-docs`, `lane-c-code-surface`, `lane-d-tokenizer-forensics`), all pinned to the base SHA, all forbidden from writing outside their one file, all forbidden from network-as-verification and from model-asset inspection. Each returned a compact handoff.
- **Lead synthesis.** The Lead read ADR-0002 in full, the migration pack entrypoint/manifest/profile design/acceptance matrix, the migration plan, the handoff state, the PR #193/#196 disposition records, and the WBS lines, then wrote the single canonical contract artifact (one writer, no concurrent editing).
- **Independent review.** A fresh reviewer that did not author the contract audited it adversarially for overclaiming, citation accuracy, coverage, lane consistency and testability. Its findings were dispositioned in the six-cycle ledger.
- **Measured evidence used.** `VERIFIED_SOURCE_FACT` statements about code only, plus reproduced suite counts at base (`experiments/persistent_local_index/tests` 310 passed / 10 skipped; `tests/gate1` 211 passed; `tests/vip_fvs` 1217 passed / 1 xfailed). No test in this work asserts tokenizer behavior, because no authentic tokenizer evidence exists to assert.

## Why the numbers that are recorded cannot be treated as the contract

| Recorded | Class | Why it is not the contract |
|---|---|---|
| `text_vocab_size: 256000` (`04:123`, `05:121`, `20:83,116`, `21:63,95`) | `OFFICIAL_EXTERNAL` | read from **mutable `main` pages**, explicitly "not local MEASURED evidence" (`20:202`); refreshed mutable targets differ from the SO400M planning pin `c65677ac…` |
| `32000` (`20:202`) | `OFFICIAL_EXTERNAL` | a documented `Siglip2TextConfig` class default, not a checkpoint value |
| `0..31999` (`design spec:112`) | `HISTORICAL_ASSERTION` | a prose summary of an external spike; no warning string, validator, tokenizer object, log or session record exists in this repository |
| `max_length=64`, `truncation=True`, `lowercase` (`04:83-88`, `05:73-78`) | `OFFICIAL_EXTERNAL` | library defaults, documented as "not checkpoint-specific" (`21:167`), yet stamped into a contract field |
| `49406` / `49407` | `HISTORICAL_ASSERTION` | neither authentic BOS/EOS nor out-of-range can be asserted; both readings stay open |
| V1 `padding=max_length` | measured for V1 only | a shorthand, declared insufficient as a complete SigLIP2 preprocessing identity (`20:54`); V1 and V2 are incompatible semantic spaces (`ADR-0002:136-144`) |

## What this run does not do

- It does not register itself in `02_PACKAGE_MANIFEST.yaml`, `00_README_AND_ENTRYPOINT.md` or `28_CHANGELOG.md`. Those are pack-owned index records; editing them is additive bookkeeping that belongs to the owner-authorized WBS/pack delta packet (the PR #196 disposition's D-3 item), not to this exclusive-ownership docs run.
- It does not edit any existing frozen doc, ADR, WBS line, snapshot, plan or run record.
- It does not create a WBS checkbox, flip one, or reopen a Gate.

## Navigation for the next reader

1. Read the contract's §0 banner and §5 unresolved questions.
2. If you are about to implement anything, read §8 (contract statement), §9 (fail-closed tests) and §12 (prerequisites) — then confirm you have an owner grant that this document explicitly does not provide.
3. If you are about to acquire or inspect a bundle, read §10 in full first.
4. If you are about to cite a tokenizer value from any record, check it against §3 and §6.
