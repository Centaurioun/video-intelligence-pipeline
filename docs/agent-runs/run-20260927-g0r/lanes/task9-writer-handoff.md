# Task9 writer handoff

- Task/lane: `BUILD-TASK9-SEAL`, `codex/g0r-task9-seal`.
- Frozen scope: V7 Task9 privacy reduced projection and S9 seal only; no live build, codesign, provider, model, host, or protected media activity.
- Base SHA: `a12ff89b4a42a003483b025dd95b43155729307e`.
- Candidate commits: `f0fdfd95511dd6a5fbba9bf7494f70cafa5612b4`, `41140022caeb440e57c402139118e4a8b967f404`, `884e9fc814135b5251fdc8f94e99197b2a96b77d`, `da88fd5ead7158f970416e92289ae2d1998d6180`, `8397fad934cf5ba6e8d8dcf14e6e13920e283b1c`, `5ac908cf46ce19076af66f2926fd32ceccc9d291`.
- Current head: `5ac908cf46ce19076af66f2926fd32ceccc9d291`.
- Changed product paths across candidate: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`, `src/gate0/feasibility/macos_stage_b_evidence_seal.py`, `tests/gate0/unit/test_evidence_projection.py`, `tests/gate0/unit/test_evidence_seal.py`.
- Verification actually run on final candidate: Python compilation of both implementation modules; `git diff --check`. Earlier generations also ran focused Task9 and full Gate0 unit tests, but the final tree-invariant generation was not accepted as green.
- Blockers: Task8 capability registry does not bind the observed N4A primitive or projection; seal therefore fails closed and does not recompute either. The frozen `SignedImageProjection` type lacks executable-region and superblob-index fields needed by the full projection contract. Current candidate is **NOT_ACCEPTED** and must not be represented as Task9 acceptance.
