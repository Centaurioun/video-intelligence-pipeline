# VIP V2 Control-Plane Integration Goal Ledger

## Goal and authority

- Goal: `VIP V2 Autonomous Control-Plane Integration and Certification`
- Portfolio: `vip-v2-execution-portfolio-20261009-v1`
- H0: `2026-10-11-vip-v2-product-execution-portfolio-root`
- Authorization: user-pasted goal file at `/Users/yusuf/.codex/attachments/f25da1ca-240e-489e-8353-589ebae5ad26/pasted-text-1.txt`; synthetic source/tests, isolated worktrees, local commits/reviews/integration only.
- Prohibited: real grants/revocations/attempts, operational Portfolio writes, READY/admission activation, native worker creation/dispatch, models/media/providers, environment mutation/install, remote push, PR #78 adoption, Gate promotion, canonical-main mutation, destructive Git.
- Expiry: 2026-10-27 23:59 Europe/Istanbul, or earlier completion/revocation/material scope change.

## Immutable anchors

- `origin/main` freshly observed `49da45ed22eaa9e033b28a1882f3bf111a4576e0`.
- Accepted Profile A/A2 input base `9293ac5180f4918826c4f94a3824cea4002aba54`, tree `02d2e56dc0cb0e72ba11d825f45074d6adba174b`.
- Profile A integration `cd93a0c558565449f5fa339d828f880f8153814f`; A2 ancestor `d746055efc70f21c4845ef32f225308bc5833396`.
- F3/F4, B2, A4 and I accepted history is preserved in ancestry; no history rewrite.
- Main shared checkout contains unrelated dirty/untracked state and remains untouched.

## Current integration state

- Controlled integration branch/worktree: `codex/vipv2-control-plane-integration-20261014` at `/Users/yusuf/.codex/worktrees/vipv2-control-plane-integration-20261014/video-intelligence-pipeline`.
- At ledger initialization: HEAD `9293ac5180f4918826c4f94a3824cea4002aba54`; tree `02d2e56dc0cb0e72ba11d825f45074d6adba174b`; clean.
- Profile A/A2 bridge review: `ACCEPT_WITH_LIMITS`, exact candidate above, reviewer `/root/profile_a2_contract`.
- Focused commands observed 2026-10-14:
  - `PYTHONPATH=scripts PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/scripts/test_vip_v2_profile_a_grant_bridge.py` — 29 passed.
  - Same command with `tests/scripts/test_vip_v2_grants.py` — 24 passed.
- Interpreter: Python 3.14.7, pytest 8.3.3. No installation or environment mutation.
- Candidate SSH signature block exists; `git verify-commit` is currently blocked because `gpg.ssh.allowedSignersFile` is unset. Status: `SIGNATURE_NOT_VERIFIED`.

## Design review checkpoint

- Initial Track A/B contract review disposition: `REVISE`.
- Reviewer finding: the bridge result was publicly constructible. Revised plan assigns Track A the bridge files and requires a module-private identity token set only by successful verification and checked by the attempt registry. This is a process-local accidental-forgery barrier only, not a same-process adversary defense.
- Reviewer finding: the single journal event must bind the full `AdmissionIntent` and complete grant context, and atomically include the consumed attempt plus complete lease snapshot.
- Coordinator ruling: journal append validation will use one observed `RefSnapshot` for head, entries and content construction, avoiding inconsistent multiple reads before expected-head publication.
- Track B output is a measured local Git/worktree record; supplied `NativeObservation` remains `MATCHED` and `grant_eligible=False`.
- Revised contract review: `ACCEPT_WITH_LIMITS` for plan commit `c9355ca9489e65d6aec650842b265f68d62a6e90` (tree `fda1cc42185804ab989439b5bcfbae0067bd3df6`), reviewer `/root/vipv2_track_ab_contract_review`.
- Reviewer added that Track B must compare measured facts against explicit externally expected commit/tree/ref inputs; it must not infer expected identity from its measured repository.
- Source writing may now begin within the exact path leases below.

## Task registry

| Task | State | Exact scope | Dependency / next action |
|---|---|---|---|
| C Profile A→A2 bridge contract | ACCEPT_WITH_LIMITS | `9293ac5`; four-path delta | Reuse; attempt is bound but not consumed. |
| A durable attempt consumption | ACCEPT_WITH_LIMITS / INTEGRATED | candidate `3974b4c6558ebb8620b9ba01d6871dca0e37cf25`, tree `aea35c7eb8593f990f142b29b7e647534dc3afae`; independent reviewer `/root/attempt_registry_review`; integration merge `38e2a8ab6e906dcc6dbb5755abc01fced3c931a8` | Eight-path scope verified; root reran four separate focused modules, 46 passed total. Limitations remain local synthetic journal, no READY/operational authority, whole-state rollback/direct-writer/ABA gaps. SSH commit signature present; verification unavailable because allowed-signers configuration is absent. |
| B measured Git/worktree binding | ACCEPT_WITH_LIMITS / INTEGRATED | original candidate `082994dd0000e128289c91e1e9a76e36d62eba8a` REVISE; repaired candidate `8cbe3a6b9ca4a4b9949b01645bdc223724211ad8`, tree `92b039dc2ed65b151ab0a8865c31cd3b897776dd`; reviewer `/root/git_source_binding_review_r2`; integrated merge `6591c6f69abbdae857b7891f1c1560d174e8eefc` | Two-path scope and 16 focused tests verified. Reviewer accepts with limits: `expected_source_identity` is echoed caller input, not measured; consumers must use commit/tree facts; TOCTOU root disappearance may raise. `grant_eligible=False`, native evidence absent. |
| D A4/I integration | IMPLEMENTED_UNREVIEWED | root-owned `admission.py`/test and `control_entry.py`/test; contract reviewer `/root/a4_i_integration_contract` ACCEPT_WITH_LIMITS | Added an additive Profile A route that checks bridge provenance/labels/signed scope, matches exact commit/tree, calls the Git binder internally, checks untrusted authority/lease claims, then consumes attempt+lease once. It returns only A4 candidate/refusal with actual local journal head. I attempt-binding remains always false; I still refuses dispatch. |
| E negative final verification | IN_PROGRESS | eight focused modules individually invoked | Root ran 153 passing tests total: admission 51, control_entry 16, attempt_registry 5, git_source_binding 16, Profile A bridge 30, journal 6, lease_registry 5, grants 24. All in the project venv with pytest plugin autoload disabled. |

## Path/resource leases

- Root is sole integration owner for A4/I files specified in the plan.
- Track A and Track B use separate named branches and clean worktrees at the exact same base. Contract review has accepted the plans with limits.
- One worker owns each assigned set; no child delegation.
- Resource: lightweight CPU only; no HEAVY_CPU, MPS or FFMPEG allocation needed.
- Active in-process child identities: `/root/vipv2_attempt_consumption` (A), `/root/vipv2_git_source_binding` (B). Each was given the exact branch/worktree/path lease and Luna Medium model policy; both started from `38b1f470531b2b80f32e000f3dd955cfd89a1c66` after the plan review.

## Evidence and limitations

- Profile A labels remain `LOCAL_OS_CLOCK_ASSUMED`, `LOCAL_CONSISTENCY_ONLY`, `WHOLE_STATE_ROLLBACK_NOT_CERTIFIED`.
- Attempt ID is signed-scope bound but not durable single-use absent Track A.
- Git source identity must be measured from local Git; native project/thread/worktree assertions remain only matched evidence.
- GitRefStore expected-object-ID CAS does not prevent ABA reset to a prior OID or independent direct-ref writers.
- No real grants, Portfolio refs, admission, READY or dispatch have been used.

## Progress checkpoint — 2026-10-14

- Root integration branch advanced by merge commit `38e2a8ab6e906dcc6dbb5755abc01fced3c931a8`, tree `b2bf40c730c4447a38f2beefb9e27117798f6579`, preserving Track A commit as second parent. The merge contains only the reviewed eight Track A paths relative to its prior root HEAD.
- Track A independent disposition is `ACCEPT_WITH_LIMITS`; reviewer did not run tests. Root independently ran the four allowed single-file commands: attempt registry 5 passed; journal 6 passed; lease registry 5 passed; Profile A bridge 30 passed.
- Track B's first exact review is `REVISE`; findings and repair assignment are recorded above. Its first candidate remains preserved and is not integrated.
- Track B repair received `ACCEPT_WITH_LIMITS`; root reran its single focused module, 16 passed. The accepted commit is preserved as a merge parent in root integration history. Its caller-supplied `expected_source_identity` field is not a measured fact and will not be consumed as provenance.
- A4/I integration contract review is `ACCEPT_WITH_LIMITS`. Track D uses only the root-owned two source/test pairs. The A4 method refuses before registry call on invalid bridge, identity, time, authority or lease input; it measures Git internally, ignores `expected_source_identity` as provenance, and returns a candidate only after the registry returns the actual append head.
- TDD observed intended RED: the new composition test failed because the A4 Profile A composition entry point did not exist; an additional measurement-error case exposed exception escape and passed after fail-closed refusal handling.
- Final focused pass 2026-10-14: 153 passed across eight individually invoked modules (51 + 16 + 5 + 16 + 30 + 6 + 5 + 24). No package/environment mutation, network, production state, or broad suite was used.
- The exact integrated Track D candidate and independent source review are pending. Existing A4 remains advisory only; I remains nondispatch; no live admission/READY state exists.

## Recovery instructions

Verify this branch/worktree and exact HEAD before continuing. Reconcile worker commits/reviews against the path leases in the plan; do not redispatch terminal tasks. Integrate only reviewed exact candidates via the coordinator branch. Refresh `origin/main` at the end; do not push or mutate main.
