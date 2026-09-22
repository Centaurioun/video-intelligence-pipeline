# Gate-0 Revision-13 Successor Candidate — Moderator Intake

Date: 2026-09-22

## 1. Frozen subject

Revision-13 proposed review subject:

- commit: `7360cfb98c619eb21850405c3da613906a595c0a`
- spec blob: `5c9749a591640bdbb7fe5966b1724621a25f883c`
- revision identity: `REVISION 13 — A2R SEED-AUTHORITY REMEDIATION SUCCESSOR`

New ruling:

- path: `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`
- blob: `96889dd8a309e5056dd8cdea7ebae9a867eae6f8`

Author verification:

- path: `docs/agent-runs/run-20260922-gate0-rev13-remediation-v1/author-final-verification.md`
- blob: `17d508c24eac88eead083db0c1289075d0ee4e79`

Later freeze-record commit:

- `468d5bcbd1c96a2368cc74ce5a1a280a9c24023c`
- freeze-record path: `docs/agent-runs/run-20260922-gate0-rev13-remediation-v1/candidate-freeze.md`
- freeze-record blob: `460fb77118800c285fdbefb91fef09115ea7f976`

The freeze commit is metadata-only and is NOT the review subject.

## 2. Independent intake verification

The author branch resolves exactly to the freeze-record commit.

The review subject is five commits ahead / zero behind Revision-12 subject
`c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`, with that subject as exact merge base.

Changed tracked paths through the review subject are limited to:

- the recovery Evidence-DAG specification;
- the new Revision-13 successor ruling;
- Revision-13 author-final-verification.

The freeze commit is one commit ahead of the review subject and changes only the freeze-record file.

Frozen implementation plan remains:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Canonical `main` remains:

`12e3b199591511f46c9e885008ad69237f462fb7`.

Gate-0 controller remains:

`246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

## 3. Governing owner decisions

### Option A

- commit: `164bec97f720683504bc740c6b4a0abccc85def9`
- blob: `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`
- token: `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

### A2R

- commit: `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd`
- blob: `591c525ce8d517d8d44e2fa9f8803a19167c2102`
- token: `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`

The candidate must preserve both without widening them.

## 4. Moderator semantic spot checks

The candidate visibly attempts all required Revision-12 remediation:

- exact A2R Python/lock and FFmpeg/ffprobe frozen identities;
- S3/S4 echo/coherence only;
- native arm64 thin/fat-slice rule;
- five explicit dependency-bearing Mach-O load-command classes;
- explicit non-edge treatment;
- context-sensitive state keyed by source identity + originating executable context;
- same-byte transient immutable source image for identity/parse/materialization;
- exact Domain P and graph-reached `/opt/homebrew/Cellar` Domain H;
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`;
- ordinary production package/install/`sys.path`/module-search/import/re-export exclusion for the test oracle.

These are candidate claims, not certification.

Author-derived mechanical echoes include:

- 12 nodes;
- 28 dependency edges;
- 29 predicates;
- 29 failure codes;
- 21 verification checks;
- 21 Tier-1 gate rows;
- 4 P19 classes;
- 2 P20 modes.

Reviewers must derive independently.

## 5. Independent review portfolio

Four genuinely independent review domains may run concurrently.

### RR13-1 — authority / C² / mechanical closure

Review formal successor authority, canonical projection, separately pinned owner decisions, future-controller lifecycle, C² compatibility, graph/predicate/code/count/reference closure and frozen-plan integrity.

### RR13-2 — oracle package/import isolation

Review only the measurement-origin/oracle surface: production package/install/source-root exclusion, ordinary `sys.path` and module-search non-resolution, plain import failure, no re-export, plus preservation of same-production-core/leaf-only/one-shot/P3a/P3b/P4 truth.

### RR13-3 — A2R frozen seed authority

Review the exact frozen Python/lock and FFmpeg/ffprobe eligibility model, evidence provenance, S3/S4 echo-only semantics, coherent toolchain-pair rule, upgrade/drift fail-closedness, native architecture authority and Domain P/H admission boundary.

### RR13-4 — Mach-O graph / context / same-byte / optional/privacy

Review the exact load-command edge universe, thin/fat slice semantics, `@loader_path`/`@executable_path`/`@rpath` context propagation, fixed-point determinism, same-byte identity/parse/materialization closure, global de-dup/family/order, system exclusion, empty optional registry, later-audit honesty and privacy.

All four lanes:

- review exactly `7360cfb98c619eb21850405c3da613906a595c0a`;
- require spec blob `5c9749a591640bdbb7fe5966b1724621a25f883c`;
- write only their own memo;
- do not edit candidate/ruling/plan/code;
- do not execute `otool`, `file`, host scans, Homebrew/pip operations, build/sign, Generation B/live Stage B, provider/model activity, dependency download or protected-media activity.

Moderator will reconcile all four before any owner approval or implementation-plan revision.
