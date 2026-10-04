# H3-A05 Refusal-Safe Publication Architecture Reconsideration

**Status:** `CORE_INTERPRETATION_REQUIRES_OWNER_DECISION`

**Task:** `H3-A05-REFUSAL-PUBLICATION-ARCHITECTURE-RECONSIDERATION`

**Frozen core:** `h3-a05-core-v1.0.0` (`e50bebd47d9af0c5bc080c36b354235518f48990de679d260c2b8330b0698dae`)

**Evidence reviewed:** generation-1 candidate `484de9f0f5a57985fbe54bc88050eb0fd9d3a748`; generation-3 candidate `bcbbb3b7e6c57e8e516c986bbdd2ede01d81835d`, tree `3501f62250f0b56d9d4a7eb153cadece501ab6a4`; independent generation-3 review findings `H3-A05-REVIEW-GEN3-P001` (HIGH) and `H3-A05-REVIEW-GEN3-P002` (LOW); independent reconsideration review commit `3a230ca9f1382ebb65b463a7de404420eb5c79df`.

The task-supplied generation-3 execution receipt reports **302 regression tests and 2 interface tests passed**. This reconsideration did not rerun that verification. The generation-3 independent review JSON is absent from the product candidate tree; the finding contents were supplied in the task and are also preserved at commit `c7cfdb013dc398cb048e74efbc10b8e7cfa6d713` under `.orchestration/remaining-work/runs/H3-A05/repair-refusal-publication/independent-review-gen3.json`.

## Decision requested

Before any fourth repair generation, the owner must decide which outcome the frozen sentence **“every refusal leaves no partial B”** governs when real-ODB publication has already made the complete candidate pack visible but the required production reread then fails:

1. **Strict refusal / zero real-ODB object delta:** every refusal must leave no new candidate objects resolvable in the real ODB and no candidate ref. This is distinct from filesystem residue: a final orphan `.idx` has no matching pack and does not make candidate objects resolvable; a non-final staging file is ignored as a pack. If the owner also requires no such filesystem residue after crashes, no ordinary process can guarantee it without recovery/cleanup authority. A post-publication verification failure still cannot satisfy zero object delta safely.
2. **Atomic complete-candidate visibility / indeterminate outcome:** a single final pack publication makes the entire already validated B candidate visible; a failed post-publication reread returns a distinct `PUBLICATION_INDETERMINATE` operational outcome, never `SealResult` and never a normal validation refusal. The complete candidate may remain unreachable in the real ODB. This relaxes the strict zero-real-ODB-delta interpretation and needs explicit authorization because the frozen core does not name this third outcome.

This is the primary unresolved contract interpretation that changes the safe architecture. Historical generation-1 evidence treats 11 unreachable real-ODB objects after refusal as a failure; generation 3's zero-object-delta result shows why strict object absence is a plausible and load-bearing reading. Conversely, “partial B” could mean an incomplete or contract-invalid candidate rather than any unreachable complete Git object. The frozen core also does not say whether orphan index/staging residue is “partial B,” or require crash-proof removal of every filesystem remnant. Recommended boundary: candidate Git objects and refs are contractually relevant; a non-resolving orphan index or non-final staging file is residue, not B, and must be reported. The owner must confirm that reading along with the post-publication operational-failure case.

## Scope and frozen invariants

This reconsideration changes documentation only. The frozen core remains byte-for-byte authoritative and is not amended by this document. No product, test, frozen-core, Atlas, or authority artifact is changed. No Gate-0 candidate verification or repair is launched here.

Any future implementation remains bound to all of these invariants:

- Task 8 commits B only after validation.
- The only parent is the exact S7 commit.
- B has exactly the eight fixed S9 projection paths.
- All inherited S7 entries are unchanged.
- Each committed projection blob is byte-equal to the corresponding handoff projection value.
- B contains no self-reference.
- A refusal does not leave partial B, under the owner-approved interpretation of that sentence.
- No cleanup may delete objects or packs by reachability guess, `git prune`, reflog expiration, `git clean`, hard reset, or broad pack deletion. No object may be removed unless a future separately authorized design proves exact exclusive ownership.

The exact path set remains the Frozen Core set under `S9/`: `S9/executable-code-region.bin`, `S9/Info.plist`, `S9/CodeResources`, `S9/superblob-index.bin`, `S9/CodeDirectory`, `S9/Entitlements.blob`, `S9/DER-Entitlements.blob`, and `S9/identity.json`.

## Product behavior versus verification behavior

**Product behavior** must construct the B tree from the eight exact handoff-projection byte strings, preserve the S7 parent tree entries, use the exact S7 commit as sole parent, and reject self-reference before real publication. Before publication, the product must validate the temporary candidate's commit, parent, tree, exact additions, inherited entries, object types, blob contents, and identity constraints. The handoff is the source of bytes; the product must not substitute a recomputed or compatibility-store value.

**Verification-only behavior** supplies an independent oracle: after a successful product call it resolves the returned commit in the real repository ODB, checks the exact parent and tree, compares inherited entries with S7, checks the exact eight additions and no extra paths, rereads all eight blobs from the real ODB and compares exact bytes to the handoff projection, and checks the no-self-reference rule. These checks must not reuse the production path/member table as their sole oracle. A test that performs this reread does not replace the product postcondition.

Because P001 identifies the missing product postcondition, a successful product call must itself perform the real-ODB reread before returning `SealResult`, unless the owner rejects that requirement as outside the frozen core. The reread must execute with the temporary `GIT_OBJECT_DIRECTORY` and temporary alternates override absent; it must target the repository's real object database. The exact checks are:

1. resolve the candidate commit by its object ID in the real ODB and confirm its type is `commit`;
2. read the commit's sole parent and require exact equality with `s7.commit_sha`;
3. resolve the commit tree in the real ODB and require exact equality with the validated candidate tree ID;
4. enumerate that committed tree, require precisely the fixed eight additions and no removals or other additions, and compare every inherited S7 entry (mode, type, and object ID) unchanged;
5. for each of the eight fixed paths, resolve a regular blob from the real ODB, read the complete blob bytes, and compare byte-for-byte to the matching handoff projection value;
6. verify that identity bytes contain no B tree, commit, or post-B identity reference forbidden by the frozen core.

The check is a production success gate: no `SealResult` is returned before all six checks pass.

## Publication boundary and state vocabulary

Git objects are immutable content-addressed objects, not a transactionally published set. A ref update can atomically publish ref names, but the frozen H3-A05 operation does not require or authorize a new branch/ref. It must not add a temporary ref as a cleanup substitute.

For the generation-3 pack strategy, the useful visibility stages are:

- `PRIVATE_TEMP`: candidate objects, pack, and index exist only in a private temporary object directory. Ordinary repository Git commands cannot resolve them unless explicitly given that object directory.
- `INDEX_VISIBLE_ONLY`: the final `.idx` name exists in the real `objects/pack` directory but the matching `.pack` does not. The index alone is not an object store publication; readers must not resolve pack objects from it.
- `PACK_VISIBLE`: the complete staged `.pack` is linked under its final name after its matching `.idx` is present. This final `.pack` name is the proposed object-visibility boundary. Fresh Git commands may now resolve objects in that pack. No ref is created.
- `REAL_ODB_VERIFIED`: the exact production reread in the real ODB has passed. Only now may the function return `SealResult`.
- `PUBLICATION_INDETERMINATE`: the final pack became visible, but the real-ODB reread failed or the process lost its result. The candidate may be complete and readable, incomplete because of storage corruption, or unavailable to a particular reader. This state cannot be converted to safe refusal by deleting the pack.

The pack file must be completely written and flushed in the private temp ODB. The index must be generated and validated from that exact pack. For same-filesystem no-clobber publication, copy the validated pack and index bytes into uniquely named, non-final staging files in the real `objects/pack` directory, flush each file, then link the staged index to its final `.idx` name first and the staged pack to its final `.pack` name second. The staging suffixes must not match Git's final `.pack`/`.idx` patterns. These staging files are filesystem residue if a process is killed before `finally` cleanup, but they are not Git-readable objects or pack indexes; record this distinction and clean only exact invocation-owned names. The final `.pack` link is the visibility boundary. Synchronize the containing `objects/pack` directory after `.idx` publication before linking `.pack`; if this sync fails, do not publish the pack, preserve/report the orphan index if ownership is uncertain, and refuse with zero candidate objects visible. After linking `.pack`, synchronize the directory again before the real-ODB reread. If this second sync fails, the pack is process-visible and host durability is uncertain: return no `SealResult`, preserve the pack, and classify the result as `PUBLICATION_INDETERMINATE`. File `fsync` alone does not establish durable directory names. The owner must confirm whether the core's “commits B” promises process-visible correctness only or host-crash durability too.

The two names are not one multi-file atomic transaction. The design instead keeps the index-only intermediate state non-resolving and uses the final pack link as the single object-visibility point. Concurrent Git readers that begin before that link may not see the new pack; readers after it may. A reader racing at the link may observe either the pre-publication set or the complete pack. Git object lookup is by content ID; no ref points at the candidate. Fresh reads after `SealResult` returns must see the published pack.

Serialize all H3-A05 pack publishers with a stable repository-local advisory lock, acquired before checking or publishing final pack/index paths and held through the real-ODB reread. Its backing file must have a stable inode and must not be unlinked while another process could be waiting on it; place it under an application-owned `.git` subdirectory, not `objects/pack`, and retain it as control metadata. This prevents cooperating product calls from racing on the same content-derived pack name. Git's unrelated pack maintenance does not honor this lock; the supported operation must either exclude concurrent ODB maintenance explicitly or handle an externally appearing identical pack without deleting its index. Once a final `.idx` link has been made, do not unlink it on a later pack-link error unless exclusive ownership is proven and no matching final `.pack` exists under the applicable writer coordination. If ownership is uncertain, preserve the index and report residue. If the matching pack exists after a link error, do not classify the event as an ordinary refusal: perform the real-ODB reread and return success only if every postcondition passes, otherwise report indeterminate. Never remove a shared pack/index to simulate rollback.

## Refusal / partial-B semantics by surface

The owner decision must distinguish the following states. The recommendation is to make each one explicit in a future core revision rather than use “partial B” as a shorthand.

| Surface | Strict interpretation | Atomic-candidate interpretation | Required treatment |
|---|---|---|---|
| Candidate ref / temporary ref | No new ref may remain; simplest is never to create one. | Same. | Avoid refs entirely. A ref is not needed for object publication or reread by object ID. |
| Real-ODB loose objects | Any new candidate object on any non-success violates the contract. | Not created by the packed publication design; unrelated concurrent objects must be preserved. | Use the isolated temporary ODB. Never roll back loose IDs by reachability. |
| Real-ODB `.idx` | An orphan index is not a resolvable candidate object but is filesystem residue. Do not remove it after publication unless exclusive ownership is proven. | Index-only name may briefly exist before pack visibility; it is a harmless non-resolving intermediate state. | Serialize cooperating product publishers by a stable advisory lock. Preserve and report an index when ownership is uncertain; do not remove an index that may be paired with another publisher's visible pack. |
| Real-ODB `.pack` | Must be absent after every refusal; after `PACK_VISIBLE`, this cannot be guaranteed without unsafe deletion. | A fully staged complete candidate pack may remain after post-publication read failure, as `PUBLICATION_INDETERMINATE`. | Never blindly unlink a final pack after it may have been read or may contain existing/shared objects. |
| Candidate commit/tree/blob object IDs | Any candidate object ID visible in real ODB violates zero-delta strict semantics, whether referenced or unreachable. | A full valid candidate object closure can be visible together at `PACK_VISIBLE`; no partial commit/tree set is intentionally published. | Re-read all closure objects from real ODB before success. Preserve unexpected state for diagnosis. |
| Inherited S7 objects | Never modified or removed. | Same. | They are borrowed/read-only inputs; no cleanup may affect them. |
| Temporary ODB / scratch | Construction objects in the unique temp ODB are outside the real ODB; residue there is a cleanup defect but not partial B. Same-filesystem staging files under real `objects/pack` are filesystem residue, not Git-resolvable objects. | Same. | Use unique task-owned names. Cleanup only the uniquely owned temp directory/staging names, and report cleanup failure. A process crash can leave staging residue; do not claim no filesystem remnants. |
| Git-visible filesystem residue | No candidate refs, resolvable objects, or final `.pack` after a strict refusal. A final orphan `.idx` or non-final staging `.tmp` is residue, not a resolvable B object, and must be reported; crash-proof absence is not guaranteed. | An orphan `.idx` before pack is not an object; a final pack after an indeterminate outcome is Git-visible. | Distinguish temporary scratch, orphan index, and final pack. Never call all three “no objects.” |

An ordinary validation refusal before `PACK_VISIBLE` can and must leave no candidate ref, no new loose object, no final pack, and no candidate object resolvable in the real ODB. If a final index was linked, unlink it only when exact exclusive ownership and absence of a matching pack are proven while publication is serialized; otherwise preserve it and report residue. A stable advisory lock serializes cooperating product publishers. Non-final temp files and directories may be removed only when their unique ownership is proven. A process crash can leave non-final staging files or an orphan final index, so the contract does not promise a globally residue-free filesystem unless a separately authorized recovery mechanism proves exact ownership.

After `PACK_VISIBLE`, post-publication reread failure or directory-sync failure must **not** trigger `git prune`, `git clean`, reflog expiration, object-ID deletion, final-pack deletion, or any other reachability-based rollback. The process must not return `SealResult`. Under strict semantics it also cannot honestly claim a refusal left no real-ODB object delta. It must surface a distinct operational `PUBLICATION_INDETERMINATE` condition with the candidate commit/tree/pack IDs and exact failed read/sync stage preserved for later owner-authorized diagnosis. Whether that distinct condition counts as a refusal is precisely the owner decision; the frozen core does not define it. No automated cleanup follows.

## Required post-publication behavior

On the success path, the product's real-ODB reread must complete before `SealResult` returns. A reread failure is never converted into success and never retried by deleting/re-publishing objects. It returns no `SealResult`; it preserves evidence and reports `PUBLICATION_INDETERMINATE` if the final pack is visible. The exception/result API must distinguish this state from pre-publication validation refusal so callers do not mistake a possibly published complete B for an absent B.

If the owner selects strict zero-delta semantics for **all** non-success returns, the proposed contract and A–E options have no safe implementation after the visibility boundary: safely retracting the pack cannot be guaranteed once a concurrent reader has observed it, and deleting an object by ID or pack path can affect other processes or shared objects. The correct action is to stop before implementation and ask for a separately authorized contract/architecture change. Do not pretend an exception is not a refusal without explicit semantics.

If the owner explicitly selects the atomic-candidate interpretation, the future implementation may proceed with one complete pack visibility event, real-ODB reread, and `PUBLICATION_INDETERMINATE` for any post-publication failure. This is not currently authorized by the frozen core.

## Alternatives and recommendation

The complete comparison is in [`alternatives.md`](../../agent-runs/run-20261005-h3-a05-publication-reconsideration/alternatives.md). The structured matrix is in [`failure-matrix.json`](../../agent-runs/run-20261005-h3-a05-publication-reconsideration/failure-matrix.json).

**Recommended architecture, conditional on owner interpretation:** retain a private temporary ODB as the construction and pre-publication validation area; serialize same-repository product publishers with a stable advisory lock; create a strict self-contained pack/index; validate and fsync both staged files; link the exact `.idx` first and sync the directory; then link the exact `.pack` last as the single visibility point and sync the directory again; perform the six real-ODB checks with temporary ODB overrides absent; return `SealResult` only after they pass. Add no refs. Before the pack link, refuse with zero candidate ODB objects; if an orphan index remains, preserve and report it when ownership is uncertain. After the pack link, preserve all objects and report `PUBLICATION_INDETERMINATE` on reread or directory-sync failure. This is the best fit for Git's object-store model if the owner accepts that a post-publication indeterminate outcome is distinct from refusal.

If the owner requires every post-publication failure to be a strict refusal with zero ODB delta, no evaluated alternative is accepted; return to architecture/contract design rather than start a fourth repair.

## Generation-3 disposition

`GEN3_CANDIDATE_VERIFY_WORTHY` is **not** the current disposition: P001 is a high finding against the required product success postcondition, and the core's post-publication failure semantics are unresolved. The second-link test's failure to assert `.idx`-before-`.pack` is LOW and independently repairable, but it does not resolve P001.

This task's terminal status is **`CORE_INTERPRETATION_REQUIRES_OWNER_DECISION`**. The independent review of the first draft requested same-pack concurrent-writer coordination/index preservation and an explicit directory-sync failure boundary; both are incorporated here. After the owner resolves refusal/residue and post-publication outcome semantics, a separately authorized fourth repair is expected unless the owner instead directs that the generation-3 candidate be verified under an explicit accepted indeterminate-publication interpretation. No candidate verification or repair is started by this task.

## Git documentation basis

Git documents object directories, loose objects, pack/index files, and alternate object stores in [gitrepository-layout](https://git-scm.com/docs/gitrepository-layout). `git-index-pack` builds an index for a pack and places the pair in `objects/pack`; its `--strict` option rejects broken objects/links ([git-index-pack](https://git-scm.com/docs/git-index-pack)). Git's receive-side quarantine is a `receive-pack` lifecycle: incoming objects are placed in a temporary quarantine and migrated after the pre-receive hook succeeds; failed pushes before migration remove that temporary directory ([git-receive-pack](https://git-scm.com/docs/git-receive-pack)). That documentation does not define a general public API for a local application to prepare arbitrary object closures, post-read their real ODB publication, and atomically roll that publication back.

These are mechanism facts, not runtime validation of this product or the host filesystem. The future repair must record the supported Git version/platform assumptions and test the precise publication ordering on the supported platforms.
