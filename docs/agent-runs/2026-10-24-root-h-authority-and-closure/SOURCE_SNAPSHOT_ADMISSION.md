# SOURCE SNAPSHOT (Gate-3 / PR #139) ADMISSION

## Verdict

**DENY — UNAUTHORIZED.** This is an authority verdict, not a technical one.

## Measured state (re-verified in this Goal)

| Field | Value |
| --- | --- |
| PR | #139 (draft) |
| branch | `implementation/deepseek-pr-closure-20261024-source-gate3` |
| head | `8a6e7a7ba5191f40380205928ed35821983bebe3` |
| tree | `eb03dad3ca9ec46ab6c6d91e39e4c5971d95df53` |
| base / merge-base | `17edacbe64983ae284f09a8386377200bf538ec3` |
| changed paths | 37 (30 non-docs) |
| source path | `src/vip_fvs/source_snapshot.py` |
| source blob | `946e20314f3868c8f651656289f60befac7eefb1` (unchanged from history) |
| source size | 32544 bytes |
| historical candidate value for comparison | PR body reported blob `3a7b8f7f…` on the *t9* branch — not this PR |

## Why it is unauthorized

1. The PR branch is **not** a `root_slots` entry, so `current_root()` resolves `NOT_OBSERVED` on it.
2. No effective Owner grant names this branch, and no task packet lists these exact paths for it.
3. The only record naming `src/vip_fvs/source_snapshot.py` is
   `authority/t9-source-snapshot-candidate-authorization-20261020-v1.json`, bound to branch
   `codex/t9-candidate-bound-authority-20261020` (commit `38ab121f6`), which is **not** an ancestor of PR #139 head or of
   `main`.
4. Historical source presence does not create current-write authority — the frozen design keeps the two predicates
   separate.
5. The canonical verifier never reads `manifest.candidate_scoped_source_authorizations`, so a candidate-scoped record
   alone cannot move the `SOURCE-AUTH` classification.

## Exact admission mechanisms proposed (see PR #144)

**Mechanism A — recommended, branch-scoped exact-path grant.** Add one prospective root slot for the PR #139 branch plus
a task packet listing exactly the 30 non-docs changed paths (no wildcard, no directory grant). No Owner witness field is
involved; effectiveness comes from the Owner merging the record into the bootstrap ref. The full exact-path list is in
`PR144: .orchestration/.../authority/proposed-not-effective/pr139-source-snapshot-admission-proposal.json`.

**Mechanism B — head-pinned candidate-scoped record.** `source-candidate-authorization.v1` bound to the exact candidate
commit/tree/blob. **Blocked**: it requires `owner_witness_path`, `owner_witness_blob_sha` and a 64-hex
`owner_decision_sha256`; the witness registry is empty and this Goal is explicitly not authorized to create an Owner
witness.

## Retroactive ratification

PR #139's bytes were written **before** any admission. If the Owner keeps head `8a6e7a7b`, that is
**RETROACTIVE_RATIFICATION** and requires an explicit Owner statement. Mechanism A is a *prospective* grant over
already-written bytes; it must not be silently treated as retroactive approval, and this Goal does not assert such
approval.

## Preservation constraints

- Do not rebase or force-push PR #139.
- Do not widen any grant to `src/vip_fvs/**` or any directory.
- Keep PR #139 in draft until the Owner decision is recorded on the bootstrap ref.
- Do not certify unrelated paths: an exact grant must not validate paths outside its explicit scope.
