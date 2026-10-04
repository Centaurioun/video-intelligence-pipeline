# Persistent Indexer Ledger v1 Task15 Verification Protocol Amendment

**Status:** OWNER-AUTHORIZED, FORWARD-ONLY TASK15 PROCEDURE AMENDMENT
**Date:** 2026-10-04
**Applies to:** Task15 in [the original 2026-10-03 implementation plan](2026-10-03-persistent-indexer-ordered-transition-ledger-v1-implementation-plan.md)
**Original plan disposition:** Preserve byte-for-byte. This amendment adds the procedure for the final Task15 rerun; it does not edit or replace the approved plan.

## Purpose and bounded interpretation

The original Task15 was written when Batch-006 was the current launch batch. It remains correct to test the immutable Batch-006 launch snapshot, but its old packets are no longer expected to be launchable after the controller frontier advances. A current refusal of one of those stale packets is therefore not automatically an implementation defect. The refusal is acceptable only when a fresh current-state check records the exact reason and that reason is supported by the current Atlas, overlay, materialized-base evidence, or terminal state.

This procedure changes only Task15's final verification classification. It does not alter implementation Tasks 1–14, weaken historical evidence checks, change source/tests/shared Atlas state, or declare Task15 implementation acceptance. In particular, the Task15 evidence at `f764ff39d7df1d4c6239fb730239fcda375364ba` records a real boolean/integer parity defect: the Python ledger validator accepted JSON `true` as ordinal 1 although the schema rejects booleans. That defect remains a blocker until the separately authorized parity repair is present and the focused/adversarial tests prove it fixed.

## Frozen analysis inputs

- Original Task15 evidence HEAD: `f764ff39d7df1d4c6239fb730239fcda375364ba` (tree `2f5231a936576a08e6b8b52720757a3072afd488`).
- Controller frontier observed for this reconciliation: `6e8f4ce4b51ec7a0ee369126603129f48bf6679`.
- The final Task15 rerun must discover and bind the controller SHA and tree observed at rerun time. It must not substitute or hard-code the analysis SHA above if the frontier has moved.
- Analysis state states H3-B04 terminal/VERIFIED, H3-A03 VERIFIED, H3-C02 advanced beyond its Batch-006 packet, H3-B05 advanced/reconciled, and H3-E02 `DIRTY_BY_CONTRACT_DELTA`. These are expected-state hypotheses to re-check against the exact rerun snapshot, not a license to waive a mismatch.

## Final Task15 acceptance procedure

Run the original plan's Step 1 focused/adversarial tests and syntax check on the exact frozen implementation candidate after the boolean/integer parity repair. Record candidate commit, tree, command, exit status, and complete summary. A missing repair, a reproduced boolean acceptance, or any other material test failure is a Task15 failure; it cannot be recast as expected packet drift.

Then perform these verification tracks without dispatching any packet:

1. **Batch-001 — historical verification.** Run its saved launch pack with `--historical-launch-pack --require-prompt-metadata`. Authenticate the exact saved manifest and each saved prompt/core/overlay evidence against its immutable launch generation. Record the pack's `generated_at_head`, exact source commit/tree, manifest digest, per-entry prompt/core/overlay digests, command, exit status, and report. Historical failure or an unresolvable saved artifact is a blocker.
2. **Batch-002 — historical verification.** Apply the same procedure and evidence fields as Batch-001. Do not use current readiness or current overlay refs to rewrite its historical meaning.
3. **Batch-006 — historical verification of its original immutable launch snapshot.** Run its saved launch pack with `--historical-launch-pack --require-prompt-metadata` against the exact snapshot from which that pack was generated. Authenticate the original manifest, generated head/tree, entries, saved prompt text, embedded frozen core and overlay, and their exact digests. Do not require the five old packets to be currently launchable. If historical authentication fails, report a real blocker; never label it expected drift.
4. **Current controller snapshot.** Freeze the repaired implementation candidate SHA/tree and the exact then-current controller SHA/tree as separate identities. Run the Atlas verifier and packet preflight code from the frozen repaired candidate against the controller snapshot as the data root, using their supported `--root` option; alternatively, if invoking the scripts from the controller checkout, prove the script and every relevant imported local helper blob is byte-identical to the repaired candidate. Record the invocation source commit/tree and script/helper blob IDs so a PASS cannot combine tests from candidate A with checks from unrelated verifier code in controller B. Require `python3 scripts/verify-remaining-work-atlas.py --root <controller-snapshot-checkout> --require-prompt-metadata` to PASS. Bind the observed controller commit/tree, Atlas and registry paths/digests, current registry tip for `persistent_index_indexer`, H3-C03 state, core path/hash and consumed indexer fingerprint, and exact V3 source/fingerprint. The C03/indexer binding must be internally coherent at this snapshot; a stale registry, wrong C03 core, missing prompt metadata, or invalid Atlas state is a failure.
5. **Former Batch-006 packet preflight.** Run current packet preflight for exactly H3-B04, H3-A03, H3-C02, H3-B05, and H3-E02, using each old Batch-006 overlay reference. Record task ID, old overlay ref, exact current core/overlay refs and hashes, current state, command, exit code, and literal refusal reason. Classify each result as:
   - `PASS` only when the old packet is genuinely launchable under the current snapshot; or
   - `EXPECTED_FAIL_CLOSED` only when preflight refuses and the exact returned reason is corroborated by that snapshot (for example, already `VERIFIED`/terminal, changed `overlay_ref`, changed materialized-base binding, or `DIRTY_BY_CONTRACT_DELTA`).

An unexplained refusal, an unexpected reason, malformed state, evidence disagreement, or a refusal caused by a current verifier/preflight regression is a Task15 failure. For every `EXPECTED_FAIL_CLOSED`, cite the exact Atlas node/state and the relevant current overlay or materialized-base path plus its commit/blob identity that corroborate that literal preflight reason; reason text alone is insufficient. The frozen focused/adversarial preflight tests and independent review must also pass. A refusal is not accepted merely because the packet came from Batch-006. Current-state preflight results never replace the historical Batch-006 authentication in item 3.

Finally run the original plan's workspace verifier, tracked-file secret audit, and `git diff --check` on the frozen implementation candidate. Obtain the requested independent read-only review against that exact candidate commit/tree and controller snapshot, covering ledger provenance and immutability, current Atlas/C03/registry coherence, the historical-vs-current split above, verifier/preflight source binding, fail-closed reason adjudication, and the boolean/integer parity repair. Resolve any material finding within existing authorized scope and rerun affected checks. Bind every result and report path in the Task15 reconciliation receipt. Do not modify the original implementation plan or historical launch evidence.

## Historical integrity rule

`--historical-launch-pack` selects historical structural validation against supplied pack entries rather than today's Atlas readiness. By itself, it is **not** proof that the manifest, candidate, core, or overlay is the exact original saved Git evidence: the current implementation can read the supplied manifest and current path contents, and historical mode does not bind all of those inputs to immutable Git object IDs. Therefore the flag's PASS is necessary structural evidence but is not sufficient historical authentication.

For each batch, Task15 must supplement the command with immutable Git-object authentication before recording historical PASS:

- identify and record the exact commit/tree containing the saved launch-pack manifest and rendered prompts (`launch_snapshot_commit` / `launch_snapshot_tree`); do not infer this commit from a mutable branch name at rerun time;
- independently bind the pack's `generated_at_head` to the exact candidate commit and tree it names;
- resolve the manifest, every rendered prompt, every referenced core, and every referenced overlay from the immutable launch-snapshot tree (or, if the pack contract locates a specific referenced artifact in the generated candidate tree, prove and record that exact path/tree relationship);
- record each path and Git blob SHA, and verify that each rendered prompt's embedded frozen core and overlay bytes match the corresponding authenticated saved core and overlay evidence; record core JSON metadata/hash where required by `--require-prompt-metadata`;
- use a deterministic object check for every recorded `(commit, path)`: require the commit object to resolve with `git cat-file -e '<commit>^{commit}'`, obtain and record `git rev-parse '<commit>^{tree}'`, obtain and record `git rev-parse '<commit>:<path>'`, and compare the bytes from `git cat-file blob '<commit>:<path>'` with the bytes being verified; record SHA-256 alongside the Git blob ID. Run this for the pack manifest, prompts, cores, overlays, and any launch-bootstrap metadata/text or preflight script relied on by the historical prompt proof. Record both launch-snapshot and `generated_at_head` commit/tree bindings when they differ;
- run `--historical-launch-pack --require-prompt-metadata` as the structural check, and bind its exact command, exit status, output, and the immutable object inventory in the receipt.

Do not let current mutable files stand in for missing historical objects. If the launch snapshot commit/tree, generated candidate commit/tree, any required blob, or the prompt-to-core/overlay identity cannot be recovered and matched, report a real historical-integrity blocker. Any mismatch, missing object, or inability to prove identity remains a blocker; do not downgrade it to `EXPECTED_FAIL_CLOSED` or current-state drift.

## Final receipt additions

The Task15 receipt must include:

- `task`: `PERSISTENT-INDEXER-LEDGER-V1-TASK15-CURRENT-STATE-VERIFICATION-PROTOCOL-RECONCILIATION` for this amendment record, and the original Task15 verification task identity for the later rerun;
- original plan path and verified byte digest;
- Task15 evidence HEAD/tree and current-controller-at-analysis SHA/tree;
- at rerun: exact implementation candidate SHA/tree and exact current controller SHA/tree;
- current registry tip and C03 state/core/hash/indexer V3 fingerprint;
- separate Batch-001, Batch-002, and Batch-006 historical authentication results and evidence digests;
- current Batch-006 Atlas verifier result;
- one current preflight result and exact reason/classification per former Batch-006 task;
- focused/adversarial/syntax/workspace/secret/diff results and independent review disposition;
- Problems, push status, and the next action.

## Required interpretation

The amendment's completion status is `TASK15_PROTOCOL_RECONCILED`; that status means only that the forward verification procedure and independent challenge are recorded. It does not mean the implementation Task15 has passed. The next implementation acceptance action is `rerun Task15 after boolean parity repair`, against the then-current controller snapshot.
