# Independent Review Record — G1.1.4 Reconciliation

- **Reviewed base:** `eaa90f3b984bae84f97f0cb229521378b24b7717`
- **Review mode:** independent read-only lane, fresh context, no coordination with the report author,
  no file edits.
- **Scope:** the three documents in this run directory, checked against the repository at the base
  commit (authority docs, WBS, ADR-0002, snapshot text, source symbols, test nodes, refs/SHAs).
- **Disposition:** `ACCEPT_WITH_LIMITS` (whole document), and `ACCEPT_WITH_LIMITS` on checking
  `WBS:127`.
- **Reviewer did NOT:** run the full 310/211/1217 suites (collection counts plus one file were used),
  re-hash the external ~812 MB V1 model bundle, verify current MPS capability, verify embedding
  numerics, inspect media, or edit any file.

## Findings raised and their resolution

| Severity | Finding | Resolution in final documents |
| --- | --- | --- |
| MAJOR | `README`/`WBS_DELTA` cited `03_V1_BASELINE_SNAPSHOT.md:128-133` for runtime provenance; that range is the non-claims tail plus the refresh checklist | Citations re-pointed to `:150` (byte-identical surface), `:152` (pilot identity), `:154` (residual `BLOCKED`), `:158` (post-adoption receipts) |
| MAJOR | `WBS_DELTA` said `:154`'s `BLOCKED` status was "superseded for provenance purposes" by `:158`; `:158` never lifts it | Reworded: `:154` is **not lifted or dispositioned**; the check is limited to provenance-identity scope and the residual `BLOCKED`/`NOT_OBSERVED` is recorded |
| MAJOR | Branch **review-tip** commits were presented as the artifact-bearing receipts | Each receipt now cites producing commit **and** review tip: `f8361c9b…`/`989c1bc6…`, `7356a1ee…`/`634bfed4…`, `e77690b9…`/`ce3f5700…`, with dispositions |
| MINOR | `semantic_index.py` path attributed to `experiments/`; `search.py:582` described as the prefix read | Corrected to `src/vip_fvs/semantic_index.py`; prefix read at `search.py:483-485`, query-dimension check at `:582-586` |
| MINOR | "0 hits repo-wide" was false (the identifier appears in handoff/plan as a future-test name) | Reworded to "no test definition or file exists" with the documentation occurrences named |
| NIT | Small range drift (`_PROFILE_SPECS`, `digest_image_preprocessing_assets`, `build_fake_profile_runtime`, V1 fixture span, `:457-458` vs `:457-459`) | **Partly corrected at the time.** Residual drift remained in `SOURCE_TEST_MAP.md` (`:46-71`, `:88-109`, `:152-197`, `:19-72`/`:28-72`, `:482-485`, `:582-585`) and `README.md` (`:482-485`, `:582-585`, `:457-458`); `_PROFILE_SPECS :16-26` and `digest_image_preprocessing_assets :126-131` were already correct. All residual ranges were corrected in the 2026-10-25 PR #196 remediation — see the addendum below. |

## Verified clean by the reviewer

PR #160 merge parents and 7-path `+1311/−32` diff; preserved-ref ancestry; existence of the cited
evidence commits and their disclosed non-ancestry; ADR-0002 status lines; WBS status text and
checkmark policy; snapshot lines; all 190 test nodes and per-file counts; claimed-absent files; zero
`src/` `siglip2` hits; zero non-test callers of `open_siglip2_session`; safety/authority wording
(no adopted-but-unapproved amendment, no authentic-V2 claim, no benchmark acceptance, no instruction
to edit the WBS/main/Gate-0/frozen contracts/Owner backup).

## Limits carried into the verdict

Checking `WBS:127` is defensible **only** as bounded provenance identity: the strongest runtime
receipt is an unmerged-branch artifact dated 2026-10-11, run at source main `748818e86`, i.e. before
PR #160 changed `storage.py`/`search.py` and before the canonical base. No current-runtime
re-execution exists, and `03_V1_BASELINE_SNAPSHOT.md:154`'s restriction on completion-runtime
applicability remains `BLOCKED`. The final documents state both limits explicitly and assign the
residual work to `G1.2.3`/`G1.3.2` (`[A]`).

## Addendum — 2026-10-25 remediation against independent review PR #196

PR #196 (head `b3ca7168174a24b08214fa153e2a182ed66dbb67`) re-reviewed the report at this base and
found the NIT disposition above overstated: five ranges were still wrong and two over-extended
ranges were unlisted. That finding (S-8) is accurate. This addendum preserves the historical row
above and records the remediation disposition:

- The residual set was audited symbol-by-symbol against base `eaa90f3b…` (270 line-reference
  tokens across the four documents; 31 cited source/test files; 0 phantom files or symbols).
- Corrected in the remediation to `SOURCE_TEST_MAP.md`/`README.md` (this record updates only its
  own disposition): `SOURCE_TEST_MAP.md:14` (`:46-66`),
  `:15` (`:73-161`), `:22` (`:107-123`), `:42` (`:483-485`, `:582-586`), `:51` (`:88-102`), `:71`
  (`:152-196`), `:80` (fixture `:19-97`; V1 `:28-53`; V2 `:54-97`); `README.md:98`/`:99`
  (`:483-485`/`:582-586`), `:140` (768-D attribution), `:198` (`:457-459`, `:582-586`), `:203`
  (absence wording), `:271-272` (validator name). The `SOURCE_TEST_MAP.md` coordinates are final-
  head line numbers; the `README.md` coordinates are pre-remediation draft (`3b62824d7`) numbers,
  retained for historical traceability.
- The finding table above is retained as the historical record of the first review; it is not
  rewritten to look correct in hindsight.
- Scope: citation accuracy only. This addendum changes no Gate state and does not lift
  `03_V1_BASELINE_SNAPSHOT.md:154`'s `BLOCKED` status.
