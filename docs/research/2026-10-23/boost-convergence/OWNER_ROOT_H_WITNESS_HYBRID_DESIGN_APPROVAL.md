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

## Normalization note (2026-10-24)

Historical evidence note appended during documentation normalization. The Owner ratification text above, including the quoted reply, is unchanged.

- **Attribution (R2 F1):** The quoted reply is an agent-transcribed receipt recorded in repository history under the Owner's shared Git identity. The commit chain is unsigned and there are no GitHub review attestations or Owner-authored review comments for these planning commits. Independent first-party attestation of the quote is **NOT_OBSERVED**. That is a verifiability gap, not evidence that the reply is false.
- **Grant/trust qualification (R2 F2):** The boundaries above are accurate for *this ratification*; they must not be read as "no implementation grant exists." A separate prospective grant `root-h-owner-witness-synthetic-20261023-v1` exists in the administrative trust tree (branch `execution/root-h-owner-witness-synthetic-20261023-v1`, writer thread `01a16aa9-9977-7f11-be40-aefbb2ffbad3`, recorded 2026-10-24, `synthetic_only: true`) for four exact paths. It authorizes no real Owner key, no real signed decision, and no production dependency acceptance. The Owner-decision-witness registry remains `records: []`, and `real_accepted_as_mutation_base_decisions_authorized` is `false`.
- **Rate this as NOT production trust:** the trust-root path, Owner-only provisioning evidence, verifier distribution and offline freshness remain **NOT_OBSERVED**, as stated above; this note does not change that status.
