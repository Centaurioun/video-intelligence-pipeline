# Final Parser Authority Review

## Preflight

- Root/repository: `Centaurioun/video-intelligence-pipeline` (`git@github.com:Centaurioun/video-intelligence-pipeline.git`)
- Worktree: `/Users/yusuf/.codex/worktrees/g0-task3-final-parser-authority-20261002/video-intelligence-pipeline`
- Branch: `agent/run-20261002-g0-task3-capture-semantics/final-parser-authority`
- Required base/head SHA: `bc9fe4b88e90b9a02b31aaf1b7919673352a8965`
- Observed HEAD SHA: `bc9fe4b88e90b9a02b31aaf1b7919673352a8965`
- Write mode: `REVIEW_ONLY`
- Exclusive allowed write path: `docs/agent-runs/run-20261002-g0-task3-capture-semantics/lanes/final-parser-authority.md`
- Preflight result: PASS; branch, worktree, repository remote, and exact HEAD match assignment.

## Scope and findings

The review stayed within the assigned parser authority question and did not run tests or modify product/test files.

## Inspected evidence

- The reviewed successor spec is the blob at `503add9cd5071e262ba05a1030c18d85c64f52cd:docs/superpowers/specs/2026-10-02-g0-task3-capture-semantics-successor-spec.md`. Its §§6–7 preserve existing format/extraction validity, say malformed/truncated/overlapping/aliased/out-of-range input refuses, and defer the fuller projection parser to Task 4. The approved Task-3 successor plan is the blob at `6413a17a605c320c2499266abf1ce15a9c127404:docs/superpowers/plans/2026-10-02-g0-task3-capture-semantics-successor-implementation-plan.md`; § synthetic fixture recipe constructs only a base CodeDirectory with version `0x20001` and a 64-bit little-endian ARM64 executable header. It does not establish acceptance of other CodeDirectory versions or define CPU/subtype/filetype/reserved predicates.
- The preserved predecessor contract is the CodeDirectory/source mapping and exact canonical fixture vector in blob `d3d7a4611e375317e651049bceb345fe0d879744` (the earlier successor spec, explicitly preserved unchanged by the new spec). It defines the fixed seven special slots, codeLimit/page-size/hash identity, 2,110-byte canonical JSON vector and digest; it does not define a CodeDirectory-version range or Mach-O CPU/subtype/filetype/reserved acceptance policy.
- The fixture helper at `tests/gate0/unit/evidence_dag_fixtures.py:65-100` emits CodeDirectory version `0x20001`, ARM64 CPU type `0x0100000c`, subtype `0`, filetype `2`, and reserved `0`. This is one positive fixture, not a policy table.
- Parser under review: `src/gate0/feasibility/macos_stage_b_evidence_projection.py:282-410`. It accepts either endian 64-bit Mach-O magic, parses header but discards CPU type, subtype, filetype, flags, and reserved fields (`:289`), requires bounded load-command traversal and one exact-size `LC_CODE_SIGNATURE` (`:291-310`), validates superblob magic/declared extent/count, five unique expected slot types, each typed blob magic and in-bounds extents (`:312-343`), and rejects overlapping blob extents (`:344-346`). CodeDirectory checks magic/minimum base-header length, self-reported length, SHA-256 type/size, seven special slots, page-size bound, codeLimit equal to signature data offset, positive codeLimit, code-slot count, identifier termination, slot extents and code/special hashes (`:347-396`).
- The parser currently uses `cd_version < 0x20001` as rejection (`:353`), while it parses only the first 44 bytes and treats the remainder as identifier/special/code hashes. Thus all higher versions pass this gate without version-specific extension-header interpretation. It checks `code_hash_end > len(cd)` rather than requiring the base-layout hash arrays to end exactly at `len(cd)` (`:361-364`). Superblob blobs must not overlap, but unreferenced gaps are not rejected (`:344-346`). The Task-3 plan's synthetic fixture and scope do not clearly require tightening those latter two relations; they are observations for plan-owner adjudication, not standalone change authority.
- The current projection tests exercise malformed header and four wrong-blob-magic cases (`tests/gate0/unit/test_evidence_projection.py:457-479`); the lane execution record reports those malformed-header/wrong-magic and other capture refusal cases (`capture-red-green.json`, item `P10`). They do not evidence an exhaustive CodeDirectory version or Mach-O header-field policy.

## Disposition

**Exact authorized CodeDirectory layout/version:** The only positive CodeDirectory version established by the approved Task-3 plan and preserved frozen synthetic fixture is base layout version `0x20001`. The specifications name the frozen CodeDirectory structure and seven-slot semantics but do not grant an open-ended `>= 0x20001` compatibility promise.

**Is `>= 0x20001` too broad?** Yes. It silently accepts versioned layouts the parser does not interpret. A minimum, plan-consistent restriction is `cd_version == 0x20001`; a higher-version allowlist or range would need governing support and version-aware layout validation. The canonical fixture remains accepted by this predicate.

**Mach-O CPU type/subtype/filetype/reserved fields:** The fixture values are evidence of the one synthetic positive input, but neither the reviewed successor spec nor approved plan defines rejection rules for these header fields. Do not add predicates for ARM64-only CPU/subtype, `MH_EXECUTE` filetype, zero flags, or zero reserved on this lane's authority. Those would be policy changes absent a cited governing clause. The parser's current behavior—requiring 64-bit Mach-O magic and well-bounded commands plus a unique well-formed signature command—is supported by the source-extraction task and its fixture, but not a complete architecture policy.

**Current malformed relations already checked:** Mach-O header truncation/magic, command table count/extent/size and exact traversal, missing/duplicate/malformed signature command, signature data bounds, superblob header/length/count, index lower/upper bounds and duplicate slot IDs, blob header/length bounds, exact required slot set and slot-specific magic, blob overlap, CodeDirectory magic/minimum header/self length, hash algorithm and dimensions, special slot count, page-size bound, codeLimit equality/positivity, code-slot cardinality, identifier offset/order/NUL termination, hash-array lower/upper bounds, code-page digests, special-slot digests including structural-zero slots. Existing capture tests additionally evidence malformed-header and wrong typed blob-magic refusal.

**Valid suggestion:** Replace the lower-bound version predicate with exact `0x20001` pending any explicit approval to support further layouts. Keep reason text generic (“unsupported or inconsistent”) if desired.

**Rejected suggestions for this bounded review:** Accept every newer CodeDirectory version just because its prefix starts with the same base fields; impose ARM64-only CPU/subtype, filetype, flags or reserved-field restrictions from the sole fixture; claim tests demonstrate untested version/header-field rejection. Exact-equality on CodeDirectory end-of-hash-array or requiring gap-free superblob packing may be sensible parser-hardening, but is not the minimum version fix and is not clearly required by the reviewed Task-3 text; defer those to explicit spec/plan mapping rather than silently broadening this recommendation.

**Smallest plan-consistent recommendation:** Constrain the CodeDirectory predicate to `cd_version == 0x20001` and add a bounded test proving the frozen `0x20001` fixture is accepted while one higher-version image refuses. Leave CPU type/subtype/filetype/reserved policy untouched unless the owner updates the approved spec/plan. This is a review recommendation only; no product or test edits were made.

`REPOSITORY_MUTATED=NO` (product/tests unchanged; only this authorized review memo was written). No tests were run.
