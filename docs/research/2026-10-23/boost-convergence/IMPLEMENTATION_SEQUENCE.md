# VIP — Dependency-Safe Core Remediation and PR Disposition Plan

**Status:** PROPOSAL FOR OWNER/DESIGN REVIEW. Non-main documentation planning only.  
**Companion:** EVIDENCE_AND_DECISIONS.md and CODEX_GOAL.md.  
**Objective:** Remove current project blockers without reopening optional Gemini/Jules PRs #99–#120, misreporting verification, or building one risky all-at-once integration.

## Decision architecture: why not a mega-sprint

- Option A (eight unrelated repair workers): reject. Multiple workers would independently fail the same Root-H admission and collide with shared verifier paths.
- Option B (merge all open Gate PRs): reject. PR #122 contains a known inverted F02 oracle, overlaps #128, and cannot be merged safely as-is.
- Option C (shared authority foundation, then bounded candidate closures): **RECOMMENDED**, conditional on a human Owner decision for new Root-H design.

## Dependency graph

~~~text
R0: preserve exact refs + local dirty work + owner reports [read-only]
 |
 +--> R1: PR #128 acceptance assessment [read-only]
 |      - existing fixes: dependency_authorized and dynamic ordinal test
 |      - independent test / contract review / exact head
 |      - outcome: ACCEPT / REMEDIATE / HOLD; NO AUTO-MERGE
 |
 +--> R2: Root-H design erratum [brainstorming; Owner review required]
        - two predicates: provenance/presence vs current mutation write permission
        - changed-path detection: HEAD vs base AND staged/unstaged/untracked state
        - negative cases, NUL-safe paths, wrong-root, stale-base, hard denial
        - no broad grant, no trust-root mutation in design stage
          |
          +--> R3: approved implementation plan + isolated verifier successor
                 (must account for PR #128 verifier lineage and exact owners)
                 +--> R4: separately authorized serialized bootstrap activation
                        exact root/branch/goal/witness/packet/two-file grant
                        +--> R5: F02 two-path RED/GREEN + review + CP3 publication
                        +--> R6: Gate3 two-path CTTS successor [independent]
                        +--> R7: Gate1 B17 digest comparison successor [independent]

R8: workspace-verifier environment/security maintenance, isolated design and
    implementation; not falsely counted as R5/R6/R7 current-write authorization.

R9: Gate2 #122/#128 selective convergence AFTER verified safe components;
    never harvest broad bundles merely to close PRs.
~~~

R1 and R2 may be undertaken in parallel as read-only/approved design analysis. Their *implementation* branches must not have overlapping exclusive ownership.

## Milestones and acceptance predicates

### M0 — Identity and preservation

- Reverify remote main, bootstrap trust anchor, PR 84/121/122/123/125/126/127/128 heads.
- Inspect the primary dirty Mac checkout without changing it.
- Reverify SHA-256 and restore ability of local Gate3 patch in a safe isolated worktree. This was BOOST-REPORTED as completed previously; do not repeat unless freshness, persistence, or drift requires.
- Inspect uncommitted admin records and candidate worktrees; preserve raw files, including B17 local SHA f54ec12aa.
- Output SHA-locked inventory with VERIFIED vs BOOST-REPORTED.

### M1 — Gate2 PR #128 acceptance dossier

- Inspect exact six-file diff relative to immutable main base.
- Check current mutation/presence semantics, dependency_authorized match, 13 amendment chain tests, schema runtime and untrusted provenance.
- Re-run candidate scoped tests in safe local environment, e.g. reported 117 tests/gate2 and 145 focused combined; freshness matters.
- Capture full workspace verifier exit 1 independently; do not relabel as PASS. Attribute baseline/candidate failures.
- Get independent reviewer against exact base/head SHAs and report no-blocker or precise repair.
- Recommend formal Owner acceptance, but do not grant it or merge main automatically.
- If R1 reveals blocking defects in #128, capture them as specific successor changes (not blind integration).

### M2 — Root-H two-predicate architecture

Before design transition apply Superpowers brainstorming against frozen Root-H spec and current verifier, compare alternatives, preserve rejected alternatives and reconsideration triggers; publish a short PROPOSED spec erratum for Owner approval. Invariant: historical presence alone never grants current write.

Proposed add-on: preserve backward-compatible SOURCE-AUTH path/class output; issue separately parseable current-write findings; verify actual edits (fixed base->HEAD, staged, unstaged, index, rename/delete, untracked), not merely path existence. Require exact root/branch/packet/witness and non-ambiguous owner; fail closed on impossible baselines or missing refs.

Do not prescribe implementation mechanism (script, dedicated check, mandatory preflight) before the design decision. An auxiliary positive report without enforcement is not completion.

Review focus: malicious names, stale refs, untracked source, historical-path modifications, broad-domain leakage, positive witness invalidity, transfer and inherited dependencies.

### M3 — Root-H authorized implementation and administrative ledger

- After design Owner approval and writing-plans, allocate exclusive verifier code/test paths and separately serialized admin writer.
- Do not directly push a stale or unreviewed local admin manifest. Reconcile active canonical bootstrap head and all recent amendments, including divergent B17 sibling 6bee12d78 if relevant.
- Use small additive prospective exact-path grant with immutable base SHA and matching branch/goal/task packet/witness; do not forge historical presence.
- Independently verify both root resolution and positive *current-write* path verdict for every approved file, plus negative off-domain and wrong-branch cases.
- Record administrative before/after SHAs; do not modify main.

### M4 — F02 correction

Only when M3 current-write admission is genuinely positive:
- Derive branch from verified current main base and pin candidate identity.
- Scope source and test changes to src/gate2/faults.py and tests/gate2/unit/test_faults.py.
- Confirm RED for empty payload, unknown outcome, observed swallowed recovery on unmodified baseline.
- Adopt contract-compatible PR #84 behavior. Never carry PR #122's inverted PASS oracle.
- Run focused tests, full Gate2 tests, changed-path/secret/authorization checks, independent review; publish only to non-main, verify remote SHA and paths.
- F02 repair does NOT confer F03 acceptance, D6 approval, or overall Gate promotion.

### M5 — Gate3 and Gate1 bounded successors (parallel only if authorized)

Gate3: preserve original patch and immutable source media. Select latest accepted container/fixture lineage (including b3f3028). Remove ambiguous synthetic four-byte CTTS fallback where applicable; exact standard table sizes/flags, signed v1 offsets, duplicate boxes, overflow/truncation, typed refusal tests. Preserve exact source PTS/timebase and VFR correctness. Source write scope: exact source_snapshot.py + exact successor test path only unless owner approves more.

Gate1: avoid treating e1475b sample-plan raw SHA emission or f54ec CLI emission as digest verification. Exact expected-vs-actual byte SHA-256 fail-closed equality, malformed hex, missing identity, cross-arm consistency receipts, negative cases. Reconcile divergent admin root. Synthetic only; no model downloads/provider, real corpus benchmarks, or model winner.

### M6 — Verifier hygiene (separate owner)

Treat four failure families individually: main-only branch condition, offline reference-pack availability versus genuine mismatch, optional ignored .env.local, and suspected task-packet string false positive in sk- scanner. Keep a real complete verifier FAIL when any actual required check fails; prove scanner change doesn't skip real credential formats. Preserve historical audit JSON without deletion. No git worktree prune, staged-file cleanup, security suppressions, or main changes without explicit authorization.

### M7 — PR disposition and next launch

- #128: accept/revise according to M1; do not auto-merge.
- #84: retain corrected F02 semantics in verified successor; historical PR may later be superseded by an accepted repair.
- #122: remain draft BLOCKED until selective components are independently verified; don't merge 46-path candidate as-is.
- #121: keep Gate3 patch preserved; no raw dirty-patch auto-merge.
- #123/#125/#127: independent bounded acceptance candidates, require exact reviews and contracts.
- #126: documentation-only optional.
- #99–#120: optional external-generated suggestions, untouched.
- Do not close or merge any PR merely to reduce GitHub's open count.

## Six-cycle iterative refinement of EACH milestone

1. Factual correctness: remote SHA, tree, actual test command + exit code.
2. Complete scope: all approved paths/contracts, no hidden missing dependency.
3. Architecture: frozen decisions, evidence taxonomy, authority chain and Gate boundaries.
4. Economics: smallest useful frontier; no redundant agents, repeated entire research, or unused concurrency filler.
5. Reliability: fail-closed negatives, recovery integrity, independent review, remote readback.
6. Handoff usability: exact unresolved issues, stop reasons, artifacts, immutable refs and next worker assignment.

## Non-negotiable STOP boundaries

Stop source mutation if no positive exact current-write authorization; stop administrative mutation if the bootstrap update would be stale, concurrent, unauthorized, or broad; stop candidate acceptance if unknown base/diff or uncovered critical test; stop canonical main merge and Gate promotion until separate explicit approval. Report a clean BLOCKED state, do not change tests or security conditions solely to force green.

Final evidence classes: MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE; NOT_OBSERVED is a state marker, not a class. Never turn semantic/video-model timestamps into edit boundaries.

**Overall product completion percentage: NOT_ESTABLISHED.**
