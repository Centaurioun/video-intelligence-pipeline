# Gate-0 Revision-18 Implementation Plan v6 — Independent Review Intake

Date: 2026-09-23

## Frozen v6 review subject

Review exactly:

- subject commit: `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`
- plan blob: `8f324fe3951b307b4f634346cff37552d2ef38d8`
- author verification path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v6/author-final-verification.md`
- author verification blob: `896ae51ffa82200cdb54de22438347d54367f37b`

Later metadata-only freeze:

- commit: `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`
- freeze path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v6/candidate-freeze-record.md`
- freeze blob: `03d7d11c5912e921efd455b1f470802a24e81a13`

The freeze commit is NOT the review subject.

## Failed predecessor plan

v5:
- subject: `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
- plan blob: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`

Binding v5-review convergence:

- commit: `35fcf85b8a3c4858b6613d2d2ab6516de2e61a90`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v5-review-v1/moderator-convergence-and-v6-remediation-direction.md`
- blob: `50cdb498c1646e7d6a4a0d09a64f031345534c17`

## Final approved design authority

- Revision-18 design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## Independent moderator preflight

Structural verification:

- v6 author branch resolves exactly to freeze commit `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d`;
- v5 subject → v6 review subject is ahead-only, merge base exactly v5 subject;
- v6 review subject is four author commits ahead, but cumulative tracked change surface is only:
  - v6 plan;
  - v6 author verification memo;
- subject → freeze is one metadata-only commit adding only the freeze record;
- v1/v2/v3/v4/v5 plan blobs remain byte-identical;
- canonical main and Gate-0 controller remain at their prior verified heads.

Exact blobs verified:

- v6 plan: `8f324fe3951b307b4f634346cff37552d2ef38d8`
- author memo: `896ae51ffa82200cdb54de22438347d54367f37b`
- freeze record: `03d7d11c5912e921efd455b1f470802a24e81a13`
- v1: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- v2: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`
- v3: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`
- v4: `fc5599caeaabe32878e1b56de75207265bad3b59`
- v5: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`

Mechanical preflight:

- implementation task count = 16;
- all declared dependencies point backward in the topological task order;
- Tasks 1–15 retain RED command/reason, GREEN command/result, git-add and commit;
- v6 expected test inventory independently expands to:
  - singleton = 200;
  - parameter families = 24;
  - parameterized nodes = 742;
  - total = 942;
  - unique = 942;
  - duplicate = 0;
- `EffectPolicy` dataclass field names/order exactly equal the sole serialized `G0_REV18_V6_EFFECT_POLICY_V1` object fields/order;
- `os_harmless_call_allowlist = []`;
- `asyncio_harmless_call_allowlist = []`;
- `multiprocessing_policy = FAIL_CLOSED_IMPORT_OR_CALL`;
- `security_relevant_unlisted_call_policy = EFFECT_UNKNOWN_FAIL_CLOSED`;
- process rules explicitly include `os.posix_spawn`, `os.posix_spawnp`, `os.fork`, `os.forkpty`, `os.system`, `os.popen`, `os.spawn*`, `os.exec*`, subprocess and asyncio subprocess surfaces;
- controlled-command manifest has 70 unique task-step records;
- exactly three records are `EXACT_BYTES` stdin commands:
  - PRETASK_BASELINE_PY
  - FV1_PY
  - FV_DRIVER_PY;
- moderator independently re-extracted all three here-doc bodies from the frozen plan and recomputed:
  - PRETASK_BASELINE_PY: 3741 octets, SHA-256 `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5`
  - FV1_PY: 1183 octets, SHA-256 `71c2dc7755156b008b639c9805bc3487c4958bd9be66e0d049265055d031f39b`
  - FV_DRIVER_PY: 916 octets, SHA-256 `e95cac418661c273caab9157bdf17d51f8e9a952f386122dd47bcad25edd69d4`
- all three values exactly match the frozen allowed-command manifest;
- source-form registry parses as 13 unique records;
- all 13 `INSERT_SOURCE_FORM` ids used by the 316 construction manifest equal the registry set exactly;
- row `REV18-ADV-160` retains normative hash `6b5133644514246d1d83ec6a1fd8edf88e0c5c2a354a93b24fb2e35afc1a688d`;
- row160 now uses `CALLABLE_MEASURER_PARAMETER`;
- its registry record freezes exact Python bytes defining `production_boundary(payload, measurer: Callable[...])` and an AST property observer;
- PRE path set = 44 unique paths;
- POST path set = 45 unique paths;
- POST-only path is exactly the implementation receipt.

These are preflight observations only, NOT independent certification.

## Review strategy

Review only the FOUR remaining v5 blockers and preserved-closure regression. Do NOT reopen unrelated Revision-18 architecture or perform a new general plan audit.

Run three independent lanes concurrently.

### V6R-1 — pytest recorder + stdin-bound controlled-run verification

Primary targets:

- V6-01 strict/non-strict XPASS under pinned pytest 8.3.3;
- V6-03 exact stdin binding and allowed-command manifest;
- FV1/FV2/FV4 interaction;
- independent 942-node inventory recomputation;
- V5-06/V5-09 regression.

### V6R-2 — single machine effect policy / default deny

Primary target:

- V6-02 exact one-machine-policy closure;
- EffectPolicy serialized/type equivalence;
- default-deny security-relevant call classification;
- process/network/traversal/local-wrapper falsifiers;
- no scanner-author widening.

### V6R-3 — closed source-form registry / row160

Primary target:

- V6-04 exact 13-entry source-form registry;
- row160 concrete callable-measurer mutation;
- used-id/registry set equality;
- exact row160 normative hash/outcome preservation;
- expectation-separation/adversarial-regression preservation;
- preserved provenance/M1R/Mach-O/P20/row21/capability-event surfaces.

All lanes review exactly:

`290f09b6363d963ce5b2b8cb699100f3a1ad78ba`

and require plan blob:

`8f324fe3951b307b4f634346cff37552d2ef38d8`.

Each lane writes only its own memo.

No plan/spec/ruling/code/test/schema mutation.
No implementation or restricted runtime activity.
