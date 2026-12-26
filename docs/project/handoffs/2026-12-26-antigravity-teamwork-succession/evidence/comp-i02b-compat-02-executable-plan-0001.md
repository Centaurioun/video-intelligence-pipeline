# COMP-I02B-COMPAT-02 executable packet plan

**Status:** executable planning artifact; implementation held pending independent review and Architect release.  
**Parent for planning:** frozen I02B2 `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`, tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`.  
**Authority:** RUL-020 COMP-D112–D123. This file grants no implementation/test authority.

## Decision

Plan compatibility with the I02B4 publication/recovery boundary as one cohesive future packet. The discriminator must be cryptographically bound to the record admission token; the current publication record has no independent record digest and `current` names a manifest digest. The implementation cannot safely add an extra JSON field and call it integrity-bound. A versioned, closed publication-record envelope plus exact token/caller migration behavior must be specified with I02B4 before implementation.

The current frozen parent lacks `personal_library_publication.py`, `personal_library_indexing.py` and `experiments/persistent_local_index/video_persistence.py`, although RC03 publication depends on those boundaries. It also lacks the RC03 model/IPC/runtime dependency closure used by indexing. Thus the packet cannot yet claim its runtime or test target set is exact. The existing approved RC03 map establishes source-level boundaries but does not authorize wholesale source convergence or settle which dependencies can be transferred safely. The next planning step is a bounded exact import/API/path-consumer closure map at the pinned RC03 and d2 foundation, then revise this packet to exact file/blob ownership. No extra discovery worker is needed absent a specific unresolved source question.

## Approved behavior requirements

1. One authoritative corrected revision derivation implementation remains in `personal_library_inventory`; compatibility calls it or a narrowly extracted shared helper. No second production UUID5 formula.
2. A publication-record schema owns the derivation ID. Bind it into verified canonical record bytes whose digest is the admission/current token. Do not change manifest v1 automatically.
3. Cold open and warm cache enforce identical compatibility. Cache entries bind record schema/token, manifest identity, and artifact identity; changed identities invalidate or force revalidation.
4. Recognized ID plus correct per-entry recomputation is compatible for formula consistency only. Historical self-consistent record without required ID, unknown/missing ID, mismatch, mixed state, missing evidence, malformed inventory, bad digest and unsupported schema refuse whole record.
5. Refusal preserves historical bytes and pointer. No migration, rewrite or operational source scan is included.
6. Current-source agreement, scan authorization, persistence compatibility and authenticity are distinct claims. Recompute is not proof of source currentness or authorized scan.

## Candidate design boundary

Proposed boundary after closure reconciliation:
- Inventory identity helper ownership: existing `src/vip_fvs/personal_library_inventory.py` at I02B2 parent, one helper extraction/refactor retaining the accepted occurrence-bound formula.
- Publication record creation/reopen, pointer-token binding and cache admission: exact RC03 `src/vip_fvs/personal_library_publication.py` plus whichever narrowly required source dependencies the read-only closure map demonstrates.
- Synthetic cases: inventory formula equivalence and publication cold/warm record compatibility, historical refusal, mixed/malformed/missing evidence, digest tamper and identity-change invalidation.
- No video indexing, model/provider calls, archive, operational database, media, migration, network, runtime activation or Gate work.

The exact changed-path set, contribution blobs, transferred unchanged paths, test files and standalone-versus-combined decision remain **NOT_FROZEN** until the closure map is complete. Do not create an implementation worktree or test attempt under this plan.

## Record/token proposal to evaluate

Version the publication record envelope (provisional v2) and use its SHA-256 as the opaque `current` token. Envelope holds its schema identifier, recognized source-revision derivation identifier, manifest SHA-256, and existing inventory/job/generation/revision/manifest record payload. Reader verifies the token against canonical bytes before parsing/admission, recomputes all occurrence-bound revisions through the single inventory helper, then validates the manifest and artifacts. Legacy files remain immutable and are refused because no bound discriminator exists. Confirm all callers that explicitly pass `manifest.sha256` to reopen before adopting this token domain; provide an explicit supported API for manifest digest lookup if required. This is a design proposal, not an accepted schema change.

## Characterization matrix

| Case | Required outcome |
|---|---|
| recognized ID, all revisions recompute; cold read | accept compatible, no provenance/currentness claim |
| same record, warm read | same compatibility decision |
| historical v1 self-consistent record without ID | refuse; preserve pointer/record |
| recognized ID, one bad revision or mixed semantics | refuse entire generation |
| missing/unknown ID, evidence, malformed inventory, unsupported schema | refuse |
| record bytes changed without token update / wrong digest | refuse before cache or manifest exposure |
| changed record, manifest or artifact identity after cache | invalidate or revalidate, then equivalent fail-closed result |
| publication's current-source rescan disagrees | refuse publication and preserve current pointer; structural reopen makes no source-currentness claim and does not access media |

Do not report scan authorization or source-currentness from stored-state recomputation.

## Dependency gates and execution envelope

- First produce and independently review exact source closure and pointer-consumer map.
- Then revise exact target edit set, exact base, branch/worktree, contributor source blobs, test entrypoints and exclusive paths.
- Independent packet review must approve the record/token boundary and all test claims.
- No tests, source transfer, implementation or worktree until a separate Architect implementation release names exact paths and one-attempt command.
- Future receipt must serialize the exact argv object used to launch the process, as COMP-D111 requires. Any test prerequisite/import-path error is not behavioral RED. Current RUL-020 I02B3 one-attempt authority does not transfer here.

## Explicit holds

No compatibility implementation, publication implementation, state reopen, migration, real media, model/provider/runtime, public operation, push, PR, merge, canonical-main change or Gate promotion is authorized by this plan.
