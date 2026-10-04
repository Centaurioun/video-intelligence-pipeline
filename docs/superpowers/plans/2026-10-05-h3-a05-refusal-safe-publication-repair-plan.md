# H3-A05 Refusal-Safe Publication Repair Plan

> **For agentic workers:** This plan is design-only until the owner resolves the core interpretation below and separately authorizes a fourth repair generation. Do not execute any source or test step from this file without that authorization.

**Goal:** Close H3-A05 generation-3 P001 by making successful `SealResult` contingent on a complete real-ODB reread, while preserving the owner-approved refusal/publication semantics.

**Architecture:** Keep candidate object construction isolated in a unique temporary ODB, serialize cooperating same-repository pack publishers with a stable advisory lock, validate exact Task-8 invariants before publication, publish a prepared index before a prepared pack with the final pack name as the visibility boundary, sync the pack directory around both final-name links, and reread commit/tree/inherited entries/path set/blob bytes from the real ODB before returning. If a post-publication read or directory sync fails, preserve the candidate and return a distinct indeterminate operational error; never roll back by deleting objects, packs, or an index whose ownership is uncertain. This architecture is conditional on owner approval that `PUBLICATION_INDETERMINATE` is distinct from a refusal and may retain a complete candidate pack. If the owner instead requires zero real-ODB delta for every non-success, stop: this plan has no safe implementation path under the frozen core.

**Tech Stack:** Python; installed Git plumbing (`read-tree`, `write-tree`, `commit-tree`, `pack-objects`, `index-pack`, `rev-list`, `rev-parse`, `ls-tree`, `cat-file`); filesystem link/fsync primitives supported by the Gate-0 runtime.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-a05-refusal-safe-publication-reconsideration.md`

## Global Constraints

- Task-8 commits B only after validation.
- B has the exact S7 commit as its sole parent.
- B adds exactly eight fixed S9 projection paths.
- Inherited S7 entries remain unchanged.
- Committed blobs are byte-equal to the handoff projection.
- B contains no self-reference.
- Every refusal leaves no partial B, as interpreted by the owner before implementation.
- Never use `git prune`, reflog expiration, `git clean`, hard reset, blind reachability-based object deletion, or pack deletion lacking separately authorized proof of exact exclusive ownership.
- No real-archive execution, provider request, cloud egress, model download, or Gate promotion.
- No canonical-main integration or push to canonical `main`.
- This plan's source/test steps remain unauthorized until a fourth repair is explicitly approved.

## Review Focus

- A production success must not bypass the real-ODB postcondition: a focused test must make real-ODB lookup/read fail after pack publication and prove that no `SealResult` is returned and the outcome is classified as indeterminate, with no cleanup attempt.
- The failure-injection test must prove `.idx` is published before `.pack`: intercept final-name links, assert exact suffix order, fail specifically at the `.pack` link, and prove the final pack/object set is unchanged.
- A real-ODB reread must compare independent handoff bytes for each of the fixed eight paths, exact parent/tree, inherited entries, and no-self-reference; the test oracle must not obtain expected paths/bytes solely from production `_MEMBER_FIELDS`.
- Filesystem/process failure before the pack link must leave no candidate object resolvable from the real ODB; an exact-owned orphan index or temp file must be surfaced as residue if cleanup fails.
- Concurrent Git readers around the pack link may observe pre-publication absence or the complete candidate; no reader may observe a deliberately published subset of candidate objects.

---

## File Structure

Candidate implementation paths are named for the future authorized repair. Do not modify them in this reconsideration task.

- `src/gate0/feasibility/macos_stage_b_evidence_seal.py` owns isolated construction, pre-publication validation, pack/index preparation, same-repository writer locking, directory sync, real-ODB reread, and the publication outcome transition.
- `src/gate0/feasibility/macos_stage_b_evidence_constants.py` owns the typed `PUBLICATION_INDETERMINATE` error subclass and immutable diagnostic fields alongside the existing `EvidenceDagError` base, unless an authorized preflight finds that the exact candidate has since moved this error contract to another module.
- `tests/gate0/unit/test_evidence_seal.py` owns exact Task-8 tree/byte/refusal and publication-boundary behavior tests.
- `docs/agent-runs/run-20261005-h3-a05-publication-reconsideration/` owns this task's decision evidence, failure matrix, and independent review; it is not a product runtime ledger and does not authorize a repair.

## Owner Decision Gate

1. Read the spec's “Decision requested” section and choose one exact contract:
   - `STRICT_ZERO_REAL_ODB_DELTA_ON_ANY_NON_SUCCESS`; or
   - `COMPLETE_PACK_MAY_REMAIN_AS_PUBLICATION_INDETERMINATE`.
2. If the strict choice is selected, do not execute Tasks 1–4 below. Return to architecture/contract revision with a separate explicit authorization, because none of the evaluated mechanisms can guarantee safe rollback after readers may observe the real-ODB pack.
3. If the atomic-candidate choice is selected, record explicit authorization for a fourth repair generation and exact error/result semantics before coding begins.
4. Rebind the selected generation-3 candidate, repository base SHA, frozen-core SHA, supported Git/platform set, and source/test paths in a fresh launch record. Stop if any consumed contract changed.

## Conditional Repair Tasks

### Task 1: Add production real-ODB postcondition

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: exact `s7`, exact handoff `members`, validated candidate commit/tree IDs, published pack ID.
- Produces: an internal verifier that uses repository Git calls with temporary ODB overrides absent; `seal_n4b()` returns `SealResult` only after the verifier passes.

- [ ] Add a focused test that intercepts one real-ODB read after the final pack link and makes it fail. Assert `SealResult` is not returned, a typed indeterminate outcome is reported, and no object deletion/unlink is attempted after pack visibility.
- [ ] Run only that focused test before implementation and confirm the current implementation fails because it returns `SealResult` without the production reread. A collection/import/environment error is not behavioral RED.
- [ ] Implement the real-ODB verifier to check: commit type and presence; exact sole parent; exact tree ID; exact eight path additions; no removed/extra paths; each inherited S7 entry's mode/type/object ID; all eight regular blobs read from the real ODB and compared to handoff bytes; no prohibited self-reference.
- [ ] Ensure verifier subprocesses omit `GIT_OBJECT_DIRECTORY` and `GIT_ALTERNATE_OBJECT_DIRECTORIES` overrides that could expose the temporary ODB. Resolve the repository's actual object directory through Git metadata.
- [ ] Run the focused success and post-publication-failure tests. Confirm success rereads from real ODB and failure never returns a `SealResult`.

### Task 2: Make post-publication failure state explicit and non-destructive

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: owner-approved `COMPLETE_PACK_MAY_REMAIN_AS_PUBLICATION_INDETERMINATE` semantics.
- Produces: a distinct `N4BPublicationIndeterminateError(EvidenceDagError)` containing `candidate_commit_sha`, `candidate_tree_sha`, `pack_sha`, and `failed_check`; this state is not a normal validation refusal and never contains a successful `SealResult`.

- [ ] Add tests for failures immediately after pack publication and during each real-ODB reread phase. Assert the indeterminate discriminator and exact diagnostic stage/IDs.
- [ ] Confirm each pre-publication refusal still leaves the complete real-ODB object-ID set unchanged and no final pack name; keep this assertion separate from temp filesystem residue.
- [ ] Implement the distinct indeterminate outcome. Do not unlink the final pack, remove object IDs, create/delete refs, prune, or clean unrelated state after the pack link.
- [ ] Run focused tests for pre-boundary refusal, post-boundary reread failure, and successful verification.

### Task 3: Harden publication order and durability reporting

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: fully validated strict pack/index bytes from the unique temp ODB.
- Produces: a final index link before a final pack link, with the final pack link as the only candidate-object visibility boundary.

- [ ] Add a same-pack concurrent-publisher test with a barrier after final `.idx` publication. One publisher makes the matching `.pack` visible while the other receives a final pack-link error; assert the losing operation never unlinks the shared `.idx`, rereads the exact candidate, and either returns only after all real-ODB invariants pass or reports `PUBLICATION_INDETERMINATE`.
- [ ] Add a stable advisory lock test across separate processes. Acquire before final-path checks, hold through reread, and prove a second product publisher cannot enter the same publication section until the first exits. Keep the lock backing file stable; do not unlink it while waiters may hold file descriptors.
- [ ] Add a test hook around final-path publication. Assert exactly one final `.idx` link occurs before exactly one final `.pack` link; inject failure on the `.pack` link; assert no candidate object-ID delta and preserve/report any final `.idx` whose exclusive ownership is uncertain.
- [ ] Add a crash/failure simulation around completed stage-file fsync, index link, index-directory sync, pack link, and post-pack directory sync. Before pack link, prove no candidate is resolvable. After pack link or if its directory sync fails, prove the operation reports indeterminate rather than trying rollback.
- [ ] Ensure the temporary pack and index are complete, strict-indexed, and fsynced before final links. Sync the containing directory after index publication before linking pack, then again after pack publication before real-ODB reread. A pre-pack directory-sync failure leaves no candidate objects; a post-pack directory-sync failure is indeterminate and never triggers cleanup.
- [ ] Record explicit supported Git versions and filesystem/platform assumptions. If no portable no-clobber publication primitive exists on a supported platform, refuse before final publication on that platform instead of replacing a pre-existing name.
- [ ] Run focused publication tests, then the exact existing H3-A05 focused suite only after the separate repair authorization permits candidate verification.

### Task 4: Run candidate verification and produce the repair handoff

**Files:**
- Modify: `docs/agent-runs/run-20261005-h3-a05-publication-reconsideration/` with the separately authorized repair ledger/handoff
- Product/test paths: only those explicitly rebound by the fourth-generation launch record

**Interfaces:**
- Consumes: implementation commit/tree; frozen core; owner decision and fourth-repair authorization; exact base SHA; complete focused test output.
- Produces: a generation-bound build/verification handoff and a disposition for independent feature review.

- [ ] After all behavior changes are complete, run `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_boundary.py` and `git diff --check` under the authorized launch. Record full command outcomes and exact candidate SHA/tree.
- [ ] Independently re-open the exact published commit/tree/blobs through repository Git helpers and record the complete parent/path/inherited-entry/byte comparison.
- [ ] Run an independent feature review against the exact candidate SHA. Resolve any HIGH/IMPORTANT finding before classifying the candidate.
- [ ] Push only the explicitly assigned execution branch after fresh fetch, required verifier/secret audit, fast-forward safety check, and exact local/remote equality confirmation. Never push or merge canonical `main`.

## Completion conditions for the future repair

- Owner-selected semantics and separate fourth-generation authorization are durably recorded.
- Success cannot bypass a fresh real-ODB reread of every frozen-core invariant.
- Pre-pack refusal leaves no new candidate object resolvable in the real ODB and no candidate ref.
- Post-pack reread failure has the owner-approved explicit state and triggers no destructive cleanup.
- Publication order is mechanically covered as `.idx` before `.pack`.
- Crash/process/concurrent-reader behavior matches the failure matrix.
- Focused verification and independent review are bound to exact candidate identity.
