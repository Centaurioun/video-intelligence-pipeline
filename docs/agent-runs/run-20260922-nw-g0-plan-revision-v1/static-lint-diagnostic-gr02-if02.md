# Static-lint diagnostic — SPL1-GR-02 / SPL1-IF-02

Date: 2026-09-22

## Scope and authority

Diagnostic-only review of:

- owned author branch: `chatgpt/gate0-plan-revision-v1@aa61215c3f3232662c29a9f687bb47779da9ed51`
- current plan blob: `de45e6c4129b18f8ebff3bba7a3022e920fe6b49`
- certified Revision-7 design: `9c9d1f7e63b7015cf628aadfd493210a430c02f7` / blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

No plan, matrix, implementation, lint, six-cycle, runtime probe, or plan-freeze action is performed here.

## SPL1-GR-02 — exact B1 preimage source

**Classification: `FUTURE_RUNTIME_SUBJECT_NOT_OBSERVED`.**

**Existing authorized retained/tracked byte-exact source: `NONE`.**

Revision-7 §8.4 defines `S8_VERIFIER_EXTRACTION_BYTES` as the exact operational N5 verifier capture and says those exact bytes are retained byte-exact in S13. It records the measured length (768 bytes) and normative B1 SHA-256, but it does not retain the 768-byte preimage in the design or any present repository fixture. Revision-7 also states that every governed subject is future-created and that no generation has run at the design base; §14.2 therefore marks the exact-S8/B1 capability and row-21 re-verification as not existing at that base.

The historical local source is not an admissible portable source. The tracked inventory records `.stage-b-build/codesign-entitlements.txt` as **UNTRACKED** scratch and records that the B1 preimage is the 768-byte XML slice within that file. The tracked repository contains the digest and descriptive provenance, not an authorized byte-exact retained S8 artifact. Revision-7 §9.4/§9.5 forbids untracked/scratch paths as retained evidence homes.

The payload-to-S8 procedure in Revision-7 §8.4 also cannot close this finding: it is explicitly `MATCHED` on one fixture, `NON_LOAD_BEARING`, not required by N8, and not a frozen algorithm. Using it to manufacture a portable B1-positive fixture would silently promote optional evidence into load-bearing authority.

**Diagnostic consequence.** Portable tests may prove B1 immutability and fail-closed behavior with nonmatching synthetic bytes, as Task 9 already does. Portable tests must not claim a B1-`SATISFIED` result by inventing or regenerating the preimage. Any positive N5/B1, row-21, or full run-to-N5/package path that materially requires the certified preimage must remain `NOT_OBSERVED` / environment-gated until a separately authorized future N5 execution produces exact S8 bytes that are lawfully retained in S13. No new fixture/artifact or B1 retargeting is justified by the present authority.

## SPL1-IF-02 — retained N4a primitive for final Tier-1 rows 2 and 4

**Classification: `ARCHITECTURE_OR_AUTHORITY_GAP`.**

**Existing retained home: `NONE`.**

Revision-7 has no retained N4a node. N4a is the build/sign sub-stage; the next retained node is S9 at N4b. The sole graph of record contains no edge from a retained artifact to an N4a handoff primitive.

The existing retained surfaces do not contain the missing fact:

- S7 retains S1/S2/S3/S4 and therefore proves the frozen intended inputs, not what N4a actually handed to the renderer/signer.
- S9/`identity.json` has the closed §8.2 field set for the sealed post-build projection; it does not record the N4a handoff, actual render-input consumption, or signer-input bytes/digest.
- S8 is the later N5 entitlement extraction and cannot retrospectively prove the N4a input handoff.
- S11 records predicate/gate results and anchored digests, but a recorded result is not the primitive needed to re-execute the §14.2 named machine check; treating it as such would make later verification self-referential.
- S12 and S10 have no authorized N4a primitive field under Revision-7's permitted dependencies/record sets.
- The tracked run ledger records generation/package/gate state in the current plan, not the N4a primitive itself.

Accordingly, retained S1/S2 plus post-build S9 cannot prove the event-level claims required by P3a/P3b/P4: that the actual N4a render consumed frozen S1 and that the actual bytes handed to the signer equalled S2 byte-for-byte. Final output equivalence is not evidence of the exact input handoff.

The current plan's `BuildHandoffRecord` is only in `self.artifacts["n4a"]` and itself carries only app path, destination token, and generation identity; the final/read-only `evaluate_tier1_gate(...)` reconstructs from repository evidence and cannot recover the missing N4a facts after that transient state is gone.

Making repository-only rows 2 and 4 re-verifiable would therefore require at least one authority-changing action listed by the diagnostic contract: a new retained field/artifact/home, a new evidence edge/node relationship, a Revision-7 schema change, or a change to Tier-1 row semantics. This memo does not select among them.

**Diagnostic consequence.** Do not patch the plan around this absence. The smallest next step is a narrow Revision-7 architecture/authority decision that explicitly resolves how the N4a P3a/P3b/P4 primitive is to remain verifiable for the later read-only gate, or explicitly revises that verification obligation.

## Shared root cause

**YES, with an important distinction.** Both findings expose the same broad sequencing/provenance mistake in the current plan: portable/final verification is asked to assert evidence whose authoritative subject arises only during a future N4a/N5 execution.

The two findings diverge after that point:

- **GR-02:** the architecture already supplies a lawful future retained home (exact S8 in S13); the current problem is that the future runtime subject does not yet exist.
- **IF-02:** the architecture supplies no retained home for the N4a primitive; even a future N4a execution would leave the later repository-only verifier without the primitive once in-memory state is gone.

Therefore GR-02 is a missing-future-subject problem, while IF-02 is a retained-evidence/architecture-authority gap.

## Terminal diagnostic state

- `STATIC_LINT_DIAGNOSTIC=COMPLETE`
- `PLAN_CHANGED=NO`
- `MATRIX_CHANGED=NO`
- `PLAN_FREEZE_CREATED=NO`
