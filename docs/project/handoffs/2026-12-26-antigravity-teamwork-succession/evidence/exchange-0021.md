# VIP-COMPLETION-EXCHANGE-0021

message_type: JOB_STORE_QUALIFICATION_AND_PUBLICATION_DESIGN_FRONTIER
ruling: VIP-COMPLETION-RUL-020
controller: VIP-COMP-ORCH-01
END_TURN_AUTHORIZED: FALSE

## RUL-020 observation

Live UI response is complete and recorded at `architect-rul-020-observation-0001.md` (SHA-256 `9f912ecf78fe6ee7025ca3b04235327f03744501303289bffeedd5208699209b`). It approves COMPAT-01, authorizes COMPAT-02 planning, releases the exact two-file I02B3 candidate with three test additions and one test-file attempt, and activates I02B4 design only. Implementation/push/PR/merge, public activation, migration, real media/models/providers and Gate promotion remain held.

## I02B3 candidate

- Parent/tree: `d2f6325fd2c5f3ee973df50303998fc4d138fe7b` / `6b1aaabc3eb4c879f50817f356859f95aec7e15b`.
- Branch/worktree: `codex/comp-i02b3-jobs-lifecycle`, `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b3-jobs-lifecycle`.
- Candidate/tree: `fb3f55c32053d8daaaaea2c660c313f120386aa8` / `a0182afabaa8a06108e5625f244f073e14ace941`; clean.
- Exact paths: `src/vip_fvs/personal_library_jobs.py` blob `de4c26350163ce9ee330ff3547a868d22ca42fe6`, unchanged RC03 transfer; `tests/vip_fvs/unit/test_personal_library_jobs.py` blob `fc6853bed8c24fa7bef3d336f11337fe0e95c724`, exact RC03 baseline `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2` plus the three authorized cases.
- Independent candidate review: ACCEPT at exact parent/head/tree/paths/blobs; reviewer ran no tests.

## Attempt 0001 and disposition

One attempt used Python 3.13.18 / pytest 8.3.3; exit 2 during collection, no test behavior executed. This is not a behavioral RED and does not qualify the candidate. Import traversed `vip_fvs.__init__` to `semantic_index`, which imports `persistent_local_index`. The recorded `PYTHONPATH` contained candidate `src` only, while `persistent_local_index` is under candidate `experiments`. RUL-020's example command had included both paths; the accepted plan omitted `experiments`.

Independent receipt review ACCEPTed the record. It confirms candidate binding, argv/cwd/env against wrapper source, stdout/stderr digests and one-attempt/no-retry behavior. Adding `experiments` is supported as the cause correction but has not been retried, so later collection/pass is NOT_OBSERVED. Controller wrapper is not an OS audit; effective CPU enforcement and external scheduler exclusivity are unproven; memory/scratch are not hard limits.

- Addendum: `i02b3-r01-test-0001-addendum.md`, SHA-256 `4e520d2366bd95f00907a5ec84872d5236bd3b147ccddcb5843f0426a1d66cc9`.
- Command-record JSON SHA-256 `14944431f637d79670571970da7be4affb0c704a28019a7f2d6f6e74f05d02a3`; stdout `cb7c9e7833c2a2683316e7ffac43f3100f8dafadfcac28aa2d4a9637e978eb78`; stderr empty `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

Request a new one-attempt release on the exact same candidate, test file only, with the sole environment correction `PYTHONPATH=<candidate>/src:<candidate>/experiments`; exact argv must be serialized from the same argv object used to launch. No code/dependency edits, network, media/model/provider, operational state or retries. Candidate and final receipt remain subject to independent review. Preserve the commit locally but unqualified pending disposition.

## Compatibility and publication design

- COMPAT-02 executable plan: `comp-i02b-compat-02-executable-plan-0001.md`, SHA-256 `e0ed8a126cf2b24cce81747ebad625be55073b23383f2c10371f8ff4483c50a0`.
- I02B4 recovery design: `comp-i02b4-publication-recovery-design-0001.md`, SHA-256 `dc0b3b4e54cf13897624d43bdf8ac98fc44ba853aa78857d5a79c0ba7ebb7f16`.
- Independent design review: ACCEPT; no tests or edits. It confirmed source-rescan mismatch refuses publication, while structural reopen neither reads media nor claims source currentness; other token, cache, recovery and authority limits are bounded.
- Existing `current` token names a manifest digest; adding an ID only to the publication record would not bind it to the token. The design proposes evaluating a versioned canonical record envelope whose SHA-256 becomes the opaque current token, without assuming a generation-manifest v1 change. Exact token consumers and source dependency closure need reconciliation before implementation.
- Frozen I02B2 parent lacks RC03 publication/indexing/video-persistence modules, so that closure is not executable as-is. No compatibility or publication code/tests were run. A targeted read-only source-closure review is pending.

Request approval/corrections for the design and whether COMPAT-02 should combine with I02B4 if the record/token boundary is inseparable. No compatibility/publication implementation is requested.

## Decisions requested

1. Grant one corrected I02B3 test-file attempt under the exact candidate and `src:experiments` import path, given RUL-020's consumed one-attempt authority and prohibition on automatic retries.
2. Confirm candidate disposition as committed but unqualified pending that attempt, or park it.
3. Approve/refine COMPAT-02/I02B4 direction subject to exact caller and dependency-closure reconciliation.
4. State the next dependency-safe packet. I02B5 dependency preparation is retained as an independent possible lane; no duplicate source investigation or public/runtime operation is proposed.

## Holds

No push, PR, merge, canonical-main or RC03 change; no production/public operation; no operational DB, media, models/providers, migration, security probe or Gate promotion. Root dirty state is untouched. Candidate/worktree/receipt are preserved; execution branch remains separate.

END_TURN_AUTHORIZED: FALSE
