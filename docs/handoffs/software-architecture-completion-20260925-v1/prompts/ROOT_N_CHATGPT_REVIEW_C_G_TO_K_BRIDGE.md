# ROOT N — CHATGPT PARALLEL REVIEW LANE C
## Root-G → Root-K Operational Bridge / Policy-Provenance Falsification


# Shared Root-N review authority

Repository: https://github.com/Centaurioun/video-intelligence-pipeline

This is a **fresh GPT-5.6 Sol / High ChatGPT review lane** for Root N of the Video Intelligence Pipeline software-architecture-completion program.

Use the Superpowers plugin. Apply:
- `using-superpowers`;
- `brainstorming` for architectural reasoning;
- `verification-before-completion` before any terminal review claim.

This lane is **STRICTLY READ-ONLY REVIEW / DESIGN ANALYSIS**.

NO implementation.
NO remediation.
NO code edits.
NO spec edits.
NO plan edits.
NO DeepSeek launcher generation.
NO GitHub writes.
NO branch/worktree creation.
NO merge/cherry-pick/rebase.
NO canonical-main mutation.
NO provider/model activity.
NO model download.
NO protected/archive media.
NO real workload execution.
NO production render/export.
NO Gate promotion.
NO destructive Git.
NO Root-O cold final audit.

GitHub is the technical source of truth. Do not substitute public web search for repository evidence.

The planning branch immediately before this five-lane prompt packet was:
`planning/software-architecture-torrent-completion-v1@0f6a8f809799f5b36ebd4eb71c78f91c38ccbda7`.

The prompt packet itself may be a documentation-only descendant of that planning SHA. Do not treat that expected documentation movement as product drift. Verify immutable inputs independently.

Canonical main expected:
`72c71b7474968fa2dc88ecf9145489226a4cc986`.

Root-N handoff:
`docs/handoffs/software-architecture-completion-20260925-v1/CHATGPT_FRESH_SESSION_ROOT_N_HANDOFF.md`
expected blob:
`31519fd4b7e5b0017c62e9c3918d908fe810da87`.

Immutable input manifest:
`docs/handoffs/software-architecture-completion-20260925-v1/root-n/IMMUTABLE_INPUTS.json`
expected blob:
`b9501ae504c77329a4fefd8da159800871327429`.

Master design:
`docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md`
expected blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`.

Master execution plan:
`docs/superpowers/plans/2026-09-25-software-architecture-torrent-completion-execution-plan.md`
expected blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`.

Immutable Root-N builder inputs:

- Root I durable head: `9a71350365d94e296255991d9628aeaf213bf459`
  - product terminal: `49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f`
- Root J durable head: `5cc12163cb251b3fc0b48d5785f5690a1701342e`
  - product terminal: `bf861a9de7925f91aecdb9c88ffda026864f0c55`
- Root K durable head: `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
  - product terminal: `ba4e0f84d957c048fd77f6b48e32506fd5975b73`
- Root L durable head: `10d496d723fcee601fe6e274e5325a3591fb74a9`
  - product terminal: `a04daad5a6494328d06561c8984fcb28a841d220`
- Root M durable head: `b6265e3d758b7d66937852165f7432f78b22a170`
  - product terminal: `ead6206a449c39ed8396220f1a6340ba56dc4f87`

Frozen K public-interface digest:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`.

Stable project invariants:

- semantic/model/provider timestamps are candidate evidence only;
- exact temporal/edit authority uses source-native PTS/timebase;
- never infer VFR frame positions as seconds × nominal FPS;
- source media is immutable unless separately authorized;
- assertion-level evidence classes are exactly:
  `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` is an availability/state marker, not an evidence class;
- do not silently upgrade evidence strength;
- Root N is convergence, not a sixth feature-development root;
- canonical main remains read-only unless the owner later gives separate exact integration authorization.

Read at minimum:
1. `AGENTS.md`
2. `docs/INDEX.md`
3. the four current project handoff/protocol files named by the Root-N handoff
4. master design and execution plan above
5. Root-N handoff
6. immutable inputs manifest
7. the acceptance reviews for I/J/K/L/M
8. the exact code/docs named by this lane

Use the owner’s six-cycle reasoning overlay:
VERIFY/SURVEY
→ MAP/PARTITION
→ THREAT/RISK
→ DESIGN/COUNTEREXAMPLE
→ REFINE/RE-ATTACK
→ PROVE/HANDOFF.

Distinguish:
- VERIFIED repository fact;
- INFERENCE;
- PROPOSED design;
- NOT_OBSERVED;
- BLOCKED.

Do not trust prior ChatGPT/DeepSeek conclusions without repository verification.


# Mission

Attempt to falsify the proposed narrow Root-N solution for Root-K `DEF-8`.

Known cross-root issue:

A completed Root-G real-source preparation result is not directly consumable by the Root-K multi-source coordinator, because K requires a strict `SourceBinding` carrying canonical Gate-0 inventory/policy/source identity. K correctly refused to synthesize that authority.

Candidate Root-N design under review:

- add the smallest **conversion/cross-binding seam**, preferably in existing `src/vip_fvs/source_adapter.py`;
- do **not** create Gate-0 policy authority;
- do **not** reinterpret Root-G request authorization as a canonical Gate-0 `PolicyDecision`;
- consume a completed Root-G preparation result together with separately supplied canonical Gate-0 inventory/policy authority;
- cross-bind real-source evidence to the Gate-0/K source identity before constructing/returning a K-acceptable binding;
- preserve the frozen K public-interface digest if possible;
- reject incompatible revision identities rather than silently rewriting them.

You are reviewing the architecture, not implementing it.

# Code/contracts to inspect

At minimum inspect the relevant accepted versions of:

Root-G/current-main:
- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/review_bundle.py`
- relevant Root-G acceptance/handoff evidence

Gate 0:
- `src/gate0/inventory.py`
- `src/gate0/policy.py`
- Gate-0 identity/contracts/schema surfaces needed to understand inventory/policy authority

Root K:
- `src/vip_fvs/source_adapter.py`
- `src/vip_fvs/coordinator.py`
- `src/vip_fvs/retrieval_adapter.py`
- Root-K handoff/defect register/interface-digest artifact
- tests that define `SourceBinding`, source ordering, policy recheck, revision identity, and multi-source behavior

Also inspect Root-L only where it constrains K interface preservation.

# Facts/hypotheses to verify

Prior preflight observed:

- Root-G `prepare_real_source` rehashes and binds real source/probe/refinement evidence, but its owner-scoped request authorization is not automatically a canonical Gate-0 discovery-policy decision.
- K `SourceBinding` carries revision reference, source path/digest, canonical inventory, policy-decision reference, custody state, and optional inventory envelope.
- K revalidates source bytes/revision/inventory identity and Gate-0 discovery policy.
- K rejects certain 64-hex logical revision IDs while Root-G permits more general nonempty revision IDs.
- Semantic/provider timestamps must never be promoted to exact edit boundaries through this bridge.

These are review hypotheses. Verify them.

# Required cross-binding properties

Determine whether the bridge must prove equality/compatibility over at least:

- canonical source path/locator semantics;
- source byte SHA-256;
- byte count where authoritative and available;
- logical source revision;
- selected stream identity;
- exact timebase/probe identity where relevant;
- Gate-0 inventory source-record identity;
- discovery-policy decision/reference;
- custody/preservation state;
- any inventory envelope identity needed by K.

Explicitly separate:
- measured real-source evidence;
- Gate-0 discovery/policy authority;
- K operational binding.

No one record may silently impersonate another authority class.

# Threats to construct

At minimum attack:

1. Root-G result accepted with no canonical Gate-0 policy;
2. policy from source A paired with Root-G result for source B;
3. inventory from revision A paired with bytes from revision B;
4. same path but changed bytes;
5. same bytes but wrong stream;
6. revision-ID normalization/rewrite hiding domain incompatibility;
7. semantic timestamp copied into exact temporal authority;
8. stale inventory envelope;
9. bridge that mutates K’s frozen existing public surface unnecessarily;
10. additive helper that bypasses K’s existing `order_source_bindings` / policy recheck;
11. Root-G successful preparation treated as sufficient authorization for later discovery/use;
12. “helpful” fallback that fabricates a `PolicyDecision`.

# Questions you must answer

- Is an additive helper in existing `source_adapter.py` the smallest safe design?
- What should its conceptual inputs/outputs be?
- Must the helper return a `SourceBinding`, or should it return an intermediate result that still passes existing K validation?
- Which checks must be performed by the bridge vs delegated to existing K validators?
- Can the bridge be implemented without changing any member of the frozen `K_INTERFACE_SURFACE`?
- If a revision-id domain mismatch is encountered, should Root N refuse, adapt via an already-authoritative mapping, or require a new owner decision?
- What minimum focused tests must later prove no authority fabrication?
- Are any Root-G or Gate-0 protected surfaces actually required to change? If yes, explain why that would force design revision.

# Non-goals

Do not design general real-media execution authorization.
Do not authorize protected media.
Do not modify Root-G.
Do not invent runtime policy.
Do not change exact temporal semantics.
Do not perform actual real-source execution.

# Required output

Return:

```
LANE_C_VERDICT=
DEF8_ROOT_CAUSE=
MINIMUM_SAFE_BRIDGE_LOCATION=
PROPOSED_CONCEPTUAL_API=
REQUIRED_INPUT_AUTHORITIES=
CROSS_BINDING_PREDICATES=
EXISTING_VALIDATORS_TO_REUSE=
AUTHORITY_FABRICATION_ATTACKS=
REVISION_ID_DISPOSITION=
K_INTERFACE_DIGEST_RISK=
PROTECTED_SURFACE_CHANGE_REQUIRED=
FOCUSED_TEST_OBLIGATIONS=
ROOT_N_SPEC_REQUIREMENTS=
OPEN_QUESTIONS_FOR_COORDINATOR=
```

Allowed verdicts:

- `PASS_NARROW_CROSS_BINDING_BRIDGE_WITH_SPEC_CONDITIONS`
- `NEEDS_DESIGN_REVISION`
- `BLOCKED_REQUIRES_NEW_AUTHORITY_OR_CONTRACT`

No code changes.
