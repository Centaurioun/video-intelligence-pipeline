# Owner Decision — Root-H Mutation-Base v2 Design Ratified

**Decision:** OWNER_APPROVED_DESIGN / READY_FOR_IMPLEMENTATION_PLANNING  
**Date:** 2026-10-23  
**Direct evidence:** The Owner's explicit reply **“Onların onaylıyorum.”**, immediately answering the request to approve the Root-H v2 design containing both `CANONICAL_REF_SNAPSHOT` and `ACCEPTED_DEPENDENCY_SNAPSHOT`.

**Approved design:** [ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md](ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md) at commit `c81a4e20b7bb72c7c4651337760446d9eaafc358`, blob `d77c263301edff43acd13f3336eab02a65103154`.

## Ratified architectural choices

1. Introduce a prospective, explicit `root-h-mutation-base.v2` discriminator while preserving the existing outer `schema_version: execution-root-task-packet.v1` unless a **separate** envelope migration is authorized.
2. Support `CANONICAL_REF_SNAPSHOT`, a fixed, authenticated commit/tree observation of canonical main.
3. Support `ACCEPTED_DEPENDENCY_SNAPSHOT`, enabled only by a separate, positively authenticated `ACCEPTED_AS_MUTATION_BASE` decision for the exact candidate and consumer scope. Ordinary PR state, CI, reviewer approval, `dependency_authorized`, or Gate evidence is never that grant.
4. Bind each task to exactly one immutable, verifiable observation and trusted record path/blob, issuer, timestamp (audit-only), ref, commit and tree; verified task/root/goal/branch/writer identity and exact write path list remain mandatory.
5. Preserve v1 schema/packets, prior trust assertions, historical `SOURCE-AUTH` evidence, and v1 mutation behavior byte-for-byte. Do not implicitly migrate or grandfather 19 legacy current-write root slots.
6. Ref advancement neither silently rebinds nor alone invalidates an already authenticated pinned observation. Changing a task's chosen commit requires a new observation and prospective task permission; explicit future revocation policy remains a separate authority matter.
7. Keep the mandatory source mutation gate and separate non-`src/` ownership enforcement. No wildcard or broad `src/**` mutation grant. No unauthorized model/media/benchmark activity.

## Status boundaries

**This Owner reply ratifies the design**, and authorizes preparing/reviewing the Superpowers `writing-plans` implementation plan and Codex execution/administration preflight.

**It does not by itself:**
- provide an active prospective Root-H current-write grant for verifier, tests, v2 schemas, admin records, or any product sources;
- approve modification or merge of PR #130, PR #128 or canonical `main`;
- authorize overwriting admin-trust evidence, accepting a dependency candidate as a mutation base, migrating all existing packets, or exercising protected/archive media, model downloads or provider calls;
- approve automatically launching an implementation wave. Execution must pass its task-scoped grant, branch and writer-owner preflight first.

**Next stage:** [v2 implementation plan](../../../superpowers/plans/2026-10-23-root-h-mutation-base-v2-successor-implementation-plan.md) — plan prepared for exact authority review, not executed.

Any new implementation-specific policy decision that widens the ratified design must be presented explicitly to the Owner; do not treat the design approval as open-ended trust-root authority.
