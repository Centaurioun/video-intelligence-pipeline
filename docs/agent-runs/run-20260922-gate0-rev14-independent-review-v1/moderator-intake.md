# Gate-0 Revision-14 Successor Candidate — Moderator Intake

Date: 2026-09-22

## 1. Frozen subject

Revision-14 proposed review subject:

- commit: `0d7e093d3651ed6d8ea1ac241291c5e964792d35`
- spec blob: `71f20ebc9a20992396cd508d1ae555d991096b55`
- revision identity: `REVISION 14 — M1R RUNTIME-CLOSURE REMEDIATION SUCCESSOR`

New successor ruling:

- path: `docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md`
- blob: `1d7ec387334edd8878aef887d75233bb7456586e`

Author verification:

- path: `docs/agent-runs/run-20260922-gate0-rev14-remediation-v1/author-final-verification.md`
- blob: `3719a24cda2f953204607bfa28d18832c79069ed`

Later freeze-record commit:

- `bdcb7b944a051646fbb02df77c6255788a41061d`
- path: `docs/agent-runs/run-20260922-gate0-rev14-remediation-v1/candidate-freeze.md`
- blob: `bfa509529e0d2dab2cf8b9b45ce47bd16e117c88`

The freeze commit is metadata only and is NOT the review subject.

## 2. Independent intake verification

The author branch resolves exactly to the freeze-record commit.

The proposed review subject is seven commits ahead / zero behind Revision-13 subject
`7360cfb98c619eb21850405c3da613906a595c0a`, with that subject as exact merge base.

Changed tracked paths through the review subject are limited to:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`;
- the new Revision-14 successor ruling;
- Revision-14 author-run documentation.

The review-subject → freeze delta is one commit and only the freeze-record file.

Frozen implementation plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical `main` remains:

`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:

`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

These are intake observations, not certification.

## 3. Governing owner decisions

### Option A

- token: `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`
- commit: `164bec97f720683504bc740c6b4a0abccc85def9`
- blob: `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`

### A2R

- token: `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`
- commit: `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd`
- blob: `591c525ce8d517d8d44e2fa9f8803a19167c2102`

### M1R

- token: `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`
- commit: `e7c3bb00fe6133d709506ab441ea1489bc20eaa8`
- blob: `ccd39d7f31241514e50156a8a68a4d7765d079d2`

All three are design/specification authority only.

## 4. Revision-13 predecessor review state

RR13-1:
- PASS
- head `135cc326bcf6c2d120f02888e41c940c6dddfa2b`
- memo blob `d672952d36971419cd8ac8dd912bd966427fbed2`

RR13-2:
- PASS
- head `55dcf0b37c95bd3d664e5a894a98b7f93e283028`
- memo blob `8aa255c3c61279c020d0c188d374fb98ae4b3dde`
- nonblocking `RR13-2-N01`: Revision-13 adversarial matrix had 78 rows, not the author's 73 echo

RR13-3:
- head `29d89a7cafcf651d737931eb71b87eb9a13b0531`
- memo blob `1740e438a748874f84c75fb1e05d26de64899cbb`
- `RR13-3-AD-01`
- `RR13-3-AD-02`
- `RR13-3-F01`

RR13-4:
- head `5efb58a42c688437a8b2986fa22b403adb25a461`
- memo blob `d805632fe981519819add28072a16275500fd1d5`
- `RR13-4-F01`
- `RR13-4-F02`

Moderator convergence:

- commit `37dbf2761f4ebfd59f129371d3eb5567b3e21cfa`
- blob `788e4e04a6c918b1fa48a44098254349bdfe950f`

## 5. Moderator semantic spot checks

Revision 14 visibly attempts the required forward remediation:

- `PYTHON_BASE_RUNTIME_ROOT_V1` derived from exact frozen interpreter/formula lineage;
- bounded run-scoped venv eligibility;
- `PYTHON_NATIVE_RUNTIME_CLOSURE_V1`;
- explicit lock-vs-native-closure semantic separation;
- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`;
- `GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`;
- `HOMEBREW_FFMPEG_KEG_ROOT_V1`;
- closed typed `TABLE-S4-A2R-M1R-ECHO-SCHEMA`;
- `MACHO_CONTAINER_SLICE_POLICY_V1`;
- explicit arm64 subtype allowlist;
- complete project-owned numeric `MACHO_LOAD_COMMAND_POLICY_V1` with default `REJECT_UNSUPPORTED`;
- preservation of context-sensitive graph closure and same-byte identity/parse/materialization;
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

These are candidate claims, not certification.

The Revision-14 Tier-1 adversarial matrix was independently counted from the frozen spec and contains exactly **157 data rows**.

## 6. High-risk review questions

### M1R root/closure identity

Review must falsify whether:

- base-runtime root derivation is single-valued;
- the run-scoped venv eligibility rule is mechanically sufficient and not path-authority by another name;
- bounded scan semantics are closed against symlink/root escape;
- native-object recognition is deterministic from bytes;
- canonical manifest serialization is byte-exact and single-valued;
- absence of the real baseline remains honest and fail-closed;
- Domain P is not accidentally broader than the frozen native profile.

### FFmpeg coherent root

Review must test copied exact binaries, different kegs, alias drift, root-shape ambiguity and whether exact executable digests plus canonical same-keg rule are sufficient.

### Numeric Mach-O policy

Review must test:

- container magic/endianness;
- full fat-table structural validation;
- ARM64 subtype/feature-bit policy;
- exact numeric command values;
- table completeness;
- unknown-command default reject;
- no dependency semantics delegated to parser-library knowledge.

### Evidence lifecycle

Review must verify that:

- synthetic M1R tests are capability evidence only;
- no real profile-freeze measurement is claimed;
- future profile-freeze measurement remains separately authorized;
- future measured digest/count would be MEASURED evidence only after actual measurement;
- a later owner-approved seed-profile record is still required before Generation-B eligibility;
- profile-freeze authorization does not imply Generation B/live Stage B/signing/provider/download/media authority.

## 7. Independent review portfolio

Four independent read-only lanes may run concurrently.

### RR14-1 — authority / C² / mechanical

Formal ruling, canonical projection, owner-decision tuples, three-phase authority, C², P19/P20, graph/predicate/code/reference mechanics, table counts, frozen-plan integrity.

### RR14-2 — M1R runtime eligibility / S4 / domain

Python base/venv root derivation, native closure identity, manifest serialization, baseline-state semantics, FFmpeg same-keg identity, S4 closed echo schema, Domain P/H and producer non-selectability.

### RR14-3 — Mach-O numeric parser closure

Container/slice table, subtype/feature bits, structural validation, exact numeric load-command policy, unknown default reject, context paths, fixed point, same-byte rule and single-valued implementability.

### RR14-4 — evidence / profile-freeze lifecycle / privacy

NOT_OBSERVED honesty, future measurement boundary, evidence-class discipline, later owner-pinning requirement, Generation-B blocked state, synthetic-vs-event separation, privacy/non-retention/later-audit honesty, no authority leakage.

All lanes:

- review exactly `0d7e093d3651ed6d8ea1ac241291c5e964792d35`;
- require spec blob `71f20ebc9a20992396cd508d1ae555d991096b55`;
- write only their own memo;
- do not edit the candidate, ruling, frozen plan, code, owner records or moderator records;
- do not execute `otool`, `file`, host scans, Homebrew/pip operations, profile-freeze measurement, build/sign, Generation B/live Stage B, provider/model activity, dependency download or protected-media activity.

Moderator will reconcile all four returns before any later owner design approval or implementation-plan revision.
