# Independent evidence reconciliation review

**Disposition: PASS — EVIDENCE_RECONCILED**

Reviewed reconciliation commit `8782f22b0b5bb279ed840daa2350b2ad21c63c36`, tree `6090835799a40cd6b04ea6292007262c0c6de145`, under contract fingerprint `fba8876c8ca4bdb3d80b847cc44ec8f4badeed2b05e9d0d53b1adf04d1bf2118`. Review was read-only apart from this memo. Scope was the reconciliation record and fresh-verification log, preserved historical artifacts named by the record, and exact candidate identity. No product or test implementation was reviewed or changed.

## Answers

1. **Does this reconcile the contradiction without inventing provenance? Yes.** It records the two incompatible observations: the immutable `green.log` named by `schema-freeze.json` says `14 passed`, while `schema-freeze.json#/green/result` says `12 passed`. The record classifies the cause as `CAUSE_NOT_OBSERVED` and expressly disclaims the proposed pre-repair-bookkeeping chronology.
2. **Is invalidating the single metadata assertion justified? Yes, for acceptance-count purposes.** The referenced immutable log is the direct artifact for that result field and contradicts the field literally. The disposition is narrowly scoped to `schema-freeze.json#/green/result`; it does not invalidate the rest of the freeze record or rewrite it.
3. **Is the 14-test execution evidence independently supported? Yes, as an evidence chain.** The record preserves the exact historical `green.log` output, `repair-green.log`, receipt, `independent-review-v2.md`, prior exact-verification report, and a fresh exact-F1 verification transcript. The transcript states candidate SHA/tree and gives the full pytest command and `14 passed in 0.01s`, followed by the requested JSON, compileall, and diff checks. I inspected this transcript but did not execute a second pytest run; this review does not claim an additional run.
4. **Is historical evidence preserved? Yes.** The reconciliation is append-only. Its recorded blob IDs and SHA-256 digests match the historical objects. The freeze file, logs, receipt, reviews, and prior verification remain unchanged.
5. **Can a future exact-F1 verifier rely on this record without weakening standards? Yes, conditional on accepting this review and reconciliation.** The verifier can use the exact direct 14-test outputs and fresh exact-candidate transcript, and disregard only the contradictory summary field. This does not infer the origin of `12`, substitute a reconstructed log, or relax candidate identity and execution requirements.

## Identity and evidence checks

- Exact F1 candidate resolves to commit `59b5c7546ee05306547fa734447db3f6988cdae5` and tree `cf8dd703ac83f3086f43820a8d4ca91adef6f753`, matching the reconciliation. The verification worktree observed in repository history is detached at that candidate.
- Exact historical artifact identities in the reconciliation were checked against `git cat-file` and SHA-256. All listed pairs match:
  - `green.log`: blob `802a94d371af97440914cc4e86c02598f0ff94e6`; SHA-256 `0a7e6392c4b22877266f80b2942ad459dbc6bd68012f1441676f5c3771248c4d`.
  - `repair-red.log`: blob `405e70a2ed2dff1e7e10ae07312e6ae616738684`; SHA-256 `f43d1118eed9ecedbdf41805076277775863b7b9ec0d6625ff46e4a5313757ed`.
  - `repair-green.log`: blob `337104859a7b830f60940ebd77a65f9bfd746a94`; SHA-256 `f7a3bec363ef6cea193d4cc7fa9ad2b56c5a7474291c49994461aa80347dc518`.
  - `schema-freeze.json`: blob `503e091de1159fcd4b7607b6df6041cfafdf85e6`; SHA-256 `50fc3e490d962d8c39f24dd41415d36452714e0e0775be07b36458e8e73e8b91`.
  - `receipt.json`: blob `5a2e9d8ae7ab11a8231bae10a2b7ac30e54069ed`; SHA-256 `03e2e367c01cc03877c71e09b6b4885dd44fb70e7e7e5adea89035ec9b51cf73`.
  - `independent-review.md`: blob `48a54ec996a9c90808316241dd28b5e21ab3ee88`; SHA-256 `a151def3974c15c48c4a58abaa69805975c3b494bb7d4db2c49e46f3cb24f023`.
  - `independent-review-v2.md`: blob `204b557f6da655e78455c5d68d5f70178debb864`; SHA-256 `a8f9d5f15ab14635041012cbb233e884b212370d4ff9cd1b2b0e4d53801afa4c`.
  - prior `verification.json`: blob `f8117a5ffb8192c39333161e6eff6ea9786f8cf6`; SHA-256 `ca28bf460097a745e921e3239a257fd7912d6a825ca94240eacaf2e780788c97`.
  - prior `review.md`: blob `fcb0fcc8a70462720fa42074574414cecda14936`; SHA-256 `725042a10d55465e01cde43863773cd024ece66eae2322fa9629556e969fbefc`.
- Git history confirms `green.log` and `schema-freeze.json` were both added in `acafbe4b2b1af47579268535115ee114361c2401`; `git log --all --follow` shows no earlier `green.log` version. The receipt was later modified in `2f5f89d5a5a22af5f33f422fe2f6c2434bff41b9`. These facts do not establish why the metadata says 12, and the reconciliation does not claim they do.
- The fresh transcript names exact F1 SHA/tree and reports 14 passed; its other check results are recorded as PASS. Those are transcript evidence reviewed here, not a test run performed by this reviewer.

## Commands and checks

- `git cat-file -t 8782f22b0b5bb279ed840daa2350b2ad21c63c36`
- `git show 8782f22b0b5bb279ed840daa2350b2ad21c63c36:<reconciliation and historical evidence paths>`
- `git log --all --oneline --follow -- <historical green.log path>`
- `git show --format= --name-status acafbe4b2b1af47579268535115ee114361c2401`
- `git show --format= --name-status 2f5f89d5a5a22af5f33f422fe2f6c2434bff41b9`
- `git cat-file blob <recorded-blob> | shasum -a 256` for each listed historical artifact.
- `git show -s --format='%H %T' 59b5c7546ee05306547fa734447db3f6988cdae5`
- `git diff --check 8782f22b0b5bb279ed840daa2350b2ad21c63c36^ 8782f22b0b5bb279ed840daa2350b2ad21c63c36` — passed.

No unsupported chronology or material evidence-integrity issue remains. A fresh exact-F1 verifier may rely on this append-only reconciliation after its acceptance, with the narrow metadata disposition stated above.
