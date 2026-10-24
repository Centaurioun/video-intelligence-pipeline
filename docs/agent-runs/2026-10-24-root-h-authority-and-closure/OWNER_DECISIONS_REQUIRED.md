# OWNER DECISIONS REQUIRED

Ordered by what unblocks the most work. Each item states the exact act and the exact artifact.

## D1 — Merge the Root-H admission packet (PR #144)

**Act:** merge PR #144 (base `execution/execution-portfolio-20260924-v1/bootstrap`) — or request edits and have it
regenerated.
**Effect:** makes root slot `root-h-authorized-final-20261024` effective for exactly two paths on branch
`implementation/deepseek-root-h-authorized-final-20261024`.
**Verification after merge:** see `PUBLISH_PROCEDURE.md` steps 4–5; expect
`SOURCE-AUTH current-root-identity=RESOLVED:root-h-authorized-final-20261024`.
**If declined:** say which of root_id / branch / writer identity / grant scope is wrong. The packet is regenerable
byte-for-byte with the same procedure.

## D2 — Re-enable `protect-portfolio-trust-bootstrap` (id 25754313)

**Act:** `gh api -X PUT repos/Centaurioun/video-intelligence-pipeline/rulesets/25754313 -f enforcement=active`.
**Why now:** it is currently DISABLED to unblock administrative maintenance. It must not stay disabled, whether or not D1
proceeds. This is a standing risk, not a convenience.

## D3 — Review and integrate PR #143

**Act:** merge order `main` ← `9715d57f` (PR #131) ← PR #143, **after** D1. Owner retains canonical-main merge authority.

## D4 — PR #139 source admission

**Act:** choose one —
(a) Mechanism A: branch-scoped exact-path grant (30 exact paths, no wildcard) — no witness needed;
(b) Mechanism B: head-pinned candidate-scoped record — requires a valid Owner witness (not producible under this Goal);
(c) deny and close.
**Additional explicit question:** if (a), is the Owner granting **prospectively** or also performs
`RETROACTIVE_RATIFICATION` of head `8a6e7a7b`? These are different decisions and must be stated separately.

## D5 — Owner Witness architecture (distinct decision, not authorized here)

**Act:** decide whether to build an independently verifiable Owner Witness mechanism: independently controlled signing
key, out-of-band public-key trust anchor, detached signatures, exact candidate/tree/path binding, freshness and replay
protection, separately trusted verifier integrity.
**Why:** today `issuer_id` is a role label, the witness registry is empty, the witness schema has no signature field, and
the resolver's trust anchor is a local branch name — so a local `git update-ref` can forge `AUTHORIZED_CURRENT`.
This Goal did not exploit it, did not provision keys, and did not activate live trust.

## D6 — Reconcile the six overlapping Root-H grants

**Act:** decide whether the six pre-existing Root-H slots keep overlapping authority over the same two files, or whether
one becomes exclusive. The new packet deliberately claims no exclusivity and revokes nothing.

## D7 — Source-class vocabulary conflicts (#121 / #128)

**Act:** decide whether `AUTHORIZED_CANDIDATE` (#121) and `AUTHORIZED_DEPENDENCY` (#128) become legitimate classes, or
whether the frozen three-state vocabulary stays closed. Neither was adopted here.
**New measured fact:** the authorized v2 base `9715d57f` (PR #131) already emits a latent `AUTHORIZED_DEPENDENCY` at
`scripts/verify-workspace.sh:2395`. It is data-gated rather than dead code: the
`goal-20261022-g1-b17-sample-plan-validation` packet does declare `source_dependency_refs` (for
`src/gate1/three_arm_compat.py`), so for that branch the class satisfies every precondition and the verifier would pass
such a path instead of listing it as `unauthorized`. It is unreachable only for *this* Root-H root, whose packet declares
no dependency refs, and `accepted_mutation_bases` is empty. This must be decided together with D9, not left implicit.

## D8 — P0-X1 scoped blast-radius

**Act:** decide whether to extend the authority manifest schema with owner-declared per-record scope, which is the only
way to get true scoped isolation instead of aggregate fail-closed denial.
**Consequence of "no":** P0-X1 stays `PARTIAL` permanently; that is an architectural limit, not a bug.

## D9 — Accepted-dependency admission

**Act:** none available yet. All accepted-dependency admission must remain DENY until independently authenticated Owner
evidence exists. No action proposed.
