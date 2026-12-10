# R246 — Owner Authorization and Readiness Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R246-OWNER-AUTHORIZED-SOURCE-PREPARATION-AND-TRUST-DESIGN`
**Disposition:** `STAGE1_TECHNICAL_PREPARATION_COMPLETE / TRUST_DESIGN_READY_FOR_ARCHITECT_REVIEW / STAGE2_HELD`

## 1. Authority carried forward

The Owner's R245 decisions, as received directly in the Architect conversation and adopted by R246, authorize preparation of exactly eight nominated local videos subject to source/authority condition handling; local-only processing; restricted local derivative data; 14-day retention; and design of one independently governed pinned local trust configuration. The Owner attested to holding rights for the requested preparation operations. This remains an Owner attestation, not independently verified third-party rights documentation. Stage 2 actual model execution and operational trust activation were expressly withheld.

R246 further authorizes only these new repository files:

- `R246_STAGE1_SOURCE_PREPARATION_REPORT.md`
- `R246_OPERATIONAL_TRUST_DESIGN.md`
- `R246_OWNER_AUTHORIZATION_AND_READINESS_RECEIPT.md`

No production source, test, dependency, runtime configuration, existing contract, historical evidence, canonical `main`, or actual pilot was authorized.

## 2. Stage 1 result

All eight allowlisted files were present as regular files, hashed, FFprobed and sampled locally. The aggregate source size was 339,656,925 bytes and aggregate reported duration was 590.236294 seconds. Twenty-four distinct source-native single-frame windows (three seek targets per file) were measured from integer PTS/timebase output. Final bounded image derivatives conform to the 960-pixel long-edge, one-MiB per-sample and 24-MiB cumulative limits.

The first image pass exceeded the long-edge limit for 21 rotated portrait samples because the filter capped width only. Those artifacts are preserved. A bounded repair resized only the same selected images; it did not select or extract additional source frames. Source SHA-256, size, modification time and inode matched after sampling for all eight files. The local evidence bundle records the exact private source mapping, hashes, PTS table, sample artifacts, preparation limits, checks and retention record. No source locator, raw media digest, frame, rights document, credential or media artifact is in Git.

The ordered sample PTS commitment is `3fd630cfdfab4c5c13114e032995185161553ccbd132ca8d57fd58d8232d3c67` under `VIP07:R246:STAGE1-ORDERED-PTS-SAMPLES:v1`. It commits only the local ordered sample projection; it is not rights evidence, semantic relevance, the final Stage 2 workload, or run authority.

Source-level semantic relevance, visual content, audio content, query crosswalk, human judgments, third-party rights records, creator/performer consent and lineage remain `NOT_OBSERVED`. The eight-source preparation set is not a decision that all eight will be included in a pilot. The eventual single pilot source, executable query/workload and resource ceilings remain to be selected/reviewed.

## 3. Trust design result

`R246_OPERATIONAL_TRUST_DESIGN.md` records the Owner-selected Option B as a proposal: one fixed local configuration, independent out-of-band issuer provenance/approval, existing ECDSA P-256/SHA-256 verifier contract if deployment is verified, current signed issuer status with fail-closed validity/revocation/rollback handling, permanent test-only classification, and distinct post-run output authentication.

It does not assert that an issuer, anchor, status service, trusted host deployment, protected monotonic state or post-run proof currently exists. It identifies the R240 operational issuer-trust gap and the separate actual-pilot output-evidence gap. A same-user privileged local rollback cannot be prevented by a plain local file; the trust boundary remains inactive unless the later implementation can establish the protected host state or obtain an independently authenticated fresh status under an explicitly approved policy.

## 4. Verification and repository checkpoint

- Authorized base commit/tree: `9b21bb87f039caa32d643b0b4d2657180c2a5c25` / `363dc0c6d5c0df01a4cdbf1664bb49c4b69448ef`.
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`.
- The containing signed Git commit and tree are the publication identities for this receipt; their exact object IDs are verified from Git metadata and reported directly to the Architect, avoiding a self-referential hash in the receipt.
- Changed paths: the three exact new R246 documentation files above.
- Canonical `main`: observed at `8b726fdb38835b808deddf6a654b22575abb3889`; no main change or integration.
- Worktree state and live execution ref: verified after final checks and fast-forward-safe publication; the exact readback is included in the direct Architect handoff.
- Static/test suites: `NOT_RUN`; this documentation-only task does not claim software tests passed.
- Workspace verifier and secret audit results are reported against the exact published HEAD in the direct Architect handoff.
- Signature verification and direct `ls-remote` readback are reported against the exact published HEAD in the direct Architect handoff.

## 5. Holds and continuation

No model was loaded and no inference, semantic indexing, retrieval, actual-pilot admission, key generation, trust activation, provider call, download, external media transfer, source modification, canonical-main integration or Gate promotion occurred. Source-derived preparation data is local-only, mode restricted, and recorded with a 14-day retention deadline of 2026-12-24 14:40:10 +03:00. Evidence is not automatically deleted.

The R246 design and preparation are delivered for direct Architect review. `R193_GOAL_COMPLETE = FALSE`; continue under the Architect's next directive. Stage 2 and trust activation remain unapproved.
