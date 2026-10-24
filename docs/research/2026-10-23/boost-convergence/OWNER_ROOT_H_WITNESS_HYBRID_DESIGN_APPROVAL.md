# Owner Ratification — Root-H Independent Witness Trust Architecture

**Date:** 2026-10-23  
**Status:** OWNER_APPROVED_ARCHITECTURE / READY_FOR_IMPLEMENTATION_PLAN_REVIEW.

The Owner explicitly replied **“Onaylıyorum”** to the immediately preceding proposal selecting:
1. Owner-controlled Ed25519 signing for independent `ACCEPTED_AS_MUTATION_BASE` decisions.
2. An **independently approved local public-key trust root**, with portable signed decision/checkpoint distribution (hybrid design).
3. A **frozen Consumer Intent** whose digest is signed, breaking the circular dependency between final task-packet blob and acceptance-decision blob.

The selected architecture is recorded in `docs/superpowers/specs/2026-10-23-root-h-owner-decision-witness-hybrid-design.md`.

**Boundaries not approved by this reply:**
- generating/provisioning real Owner private keys or changing Owner OS/security accounts and ACLs;
- unconditionally enabling `ACCEPTED_DEPENDENCY_SNAPSHOT` on PR #131;
- signing or granting a real dependency candidate acceptance;
- source/test/schema/trust writes without a new exact authorized root/goal/branch/writer/path and admin authority;
- merging PR #128, #130 or #131, changing canonical `main`, rewriting historic trust, migrating legacy packets, or promoting Gates.

The exact local trust-root storage path, Owner-only provisioning evidence, immutable verifier distribution/control and offline freshness mechanism are **not independently observed**. They must be verified operationally before claiming Admin-independent issuer authentication. Choosing raw Ed25519 + RFC 8785 JCS as a wire format is a concrete implementation proposal in the design document, not proof of deployed keys or a real signed decision.

**Observed repository identities at design planning:** `main=17edacbe64983ae284f09a8386377200bf538ec3`, `bootstrap trust=ae048af1898aadd30088eaf984d665b40cb8614b`, PR #131 head `9715d57fc898ef5ad35c17d2f14e99904c5b8be4`. Reverify on every execution.

**Next:** `docs/superpowers/plans/2026-10-23-root-h-owner-decision-witness-implementation-plan.md` with an explicit authorization/operational bootstrap gate; no code or trust action implied by publication of these documents.
