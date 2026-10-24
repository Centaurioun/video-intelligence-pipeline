# Root-H Converged Security Invariant Matrix

**Instance:** VIP-IMP-A-RootH-Security · **Goal:** VIP-IMPL-20261024-A · **Role:** Root-H convergence root (matrix derived by lane `matrix-deriver`) · **English only**

Source: 68 requirement rows in `/tmp/vip-r1/DECISION_MATRIX.json` (A18/B12/C12/D14/E7/F5), the R1 reports, and the frozen spec `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md` (RH1). No requirement ID is invented; every one of the 68 IDs appears exactly once below.

**Scope (read first):** this matrix states the **TARGET** invariant state for the full
recommended convergence proposal (PR #131 verifier tree as base + the complete P0 fix set
P1–P6/H1 + PR #132 synthetic-harness adoptions), as derived in Cycle 2. It is **not**
the as-built status of the frozen candidate. The frozen candidate
`1bf4b71c6d036d388078902cb69e81badbc2f604` implements only **P1, P2, P3 and H1**; rows
that depend on P4, P5, P6, P0-X1 or P0-X2 are therefore marked `TARGET_ONLY` below. See
"As-built status of the frozen candidate" at the end of this document.

**Target candidate:** PR #131 verifier tree as base + P0 fixes + PR #132 synthetic witness harness adoptions (R1 `FINAL_REPORT.md` §6). R1 measured metric: #131 is the only candidate functional on the real frozen corpus; #130 = `REJECT_MERGE_AS_IS / RETAIN_SELECTED_BEHAVIOR`; #132 = `RETAIN_BEHAVIOR_AS_SYNTHETIC_HARNESS / NOT_MERGE_BASE`.

## Legend

| Field | Values / meaning |
|---|---|
| Target state | `SATISFIED` (the full proposal satisfies, or correctly denies by design) · `TARGET_ONLY` (satisfied only when the named P0 fix lands or its evidence exists; **not** implemented in the frozen candidate) · `PARTIAL` (accepted residual P1) · `BLOCKED` (needs Owner authority) · `NOT_APPLICABLE` (none assigned; BND-01 is BLOCKED, not N/A) |
| Convergence action | `KEEP` retain base/helper behavior · `FIX_P0` required before integration · `FIX_P1` non-blocking hardening, target PARTIAL · `DEFER_OWNER_AUTH` blocked on Owner · `DENY_BY_DESIGN` unconditional denial preserved |
| Evidence anchor | RH1 = frozen spec section; `R1 <ID>` = DECISION_MATRIX row; `SAT` = candidate status; probe IDs A1–A24 / I2 / I3 / I8 / U6c/U6d / H1 / D / F as measured in R1 |

> FIX_P0 rows are `PARTIAL` or `MISSING` in the current #131 baseline and reach `SATISFIED` only when the stated P0 fix lands; the anchor names the baseline defect. DESIGN_DERIVED rows (SRC-12, SNAP-10, SNAP-12, WIT-04…WIT-13, FAIL-07) cite PR-129-only documents: they express security direction, not published normative obligation (R1 §2.1).

## Area A. Current-write admission — 18 requirements

Counts: FIX_P0 4, FIX_P1 1, KEEP 13. Target states: PARTIAL 1, SATISFIED 16, TARGET_ONLY 1 (ADM-06).

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| A | ADM-01 | Historical source presence and current implementation write authorization are independent predicates and must never be collapsed into one boolean. | SATISFIED | KEEP | RH1 §4.3; R1 ADM-01; all-three SAT; OD1 inv1 |
| A | ADM-02 | A current-write claim requires a positive authorization chain naming that root and that exact path or recorded domain. | SATISFIED | KEEP | RH1 §4.2, §9.2; R1 ADM-02; all-three SAT |
| A | ADM-03 | An explicit implementation_authorized=false in owner authority is a hard denial and cannot be overridden by code. | SATISFIED | KEEP | RH1 §4.2; R1 ADM-03; all-three SAT |
| A | ADM-04 | Root identity derives only from an exact checked-out-branch match against owner metadata; NOT_OBSERVED or AMBIGUOUS never yields current authorization, and no caller, branch-local or mutable-ref fallback may inject a root. | SATISFIED | FIX_P0 | RH1 §8.1, §9.1-9.2; R1 ADM-04 (#131 PARTIAL: local-ref fallback); A5, A24; P1 |
| A | ADM-05 | Every current-write claim requires a positive witness whose archetype scope, root, path and expiry are bound by consumed authority rather than an unbound witness shape. | PARTIAL | FIX_P1 | RH1 §6, §11.3; R1 ADM-05 (#131/#132 SAT; archetype (a) unbound); OD1 inv4 |
| A | ADM-06 | Authorization uses exact literal path membership only; wildcards, recursive `/**`, prefix and adjacent-prefix grants grant nothing and recorded product_paths must be honoured. | TARGET_ONLY | FIX_P0 | RH1 §5.1, §6.1, §13; R1 ADM-06 (#131 PARTIAL: legacy expansion, /** admitted); A7; P4 |
| A | ADM-07 | Transfer overlap and non-overlap must be validated so a prospective grant cannot span or collide with a sibling root's exact domain. | SATISFIED | KEEP | RH1 §11.3; R1 ADM-07 (#131 domain parser retained); V2D |
| A | ADM-08 | The mutation gate must be mandatory on the executable verifier path, not an optional or nonfunctional branch. | SATISFIED | KEEP | OD1 inv4; R1 ADM-08 (#131 SAT); A17 |
| A | ADM-09 | The comparison base is bound to a validated task packet and no CLI, environment or caller value may override it. | SATISFIED | KEEP | OD1 inv4; R1 ADM-09; all-three SAT |
| A | ADM-10 | The bound base must resolve locally and be an ancestor of the consuming HEAD, else the check denies. | SATISFIED | KEEP | ER; OD1 inv4; R1 ADM-10; all-three SAT |
| A | ADM-11 | Enumeration must cover committed, staged, unstaged, created, deleted, renamed (both sides), intent-to-add, untracked, ignored and index-flag-hidden (skip-worktree/assume-unchanged) src paths. | SATISFIED | FIX_P0 | RH1 §10; OD1 inv4+c1; R1 ADM-11 (#131 PARTIAL: skip-worktree blind spot); A1, A2, A8, A16; P2 |
| A | ADM-12 | Enumeration is NUL-delimited, byte-safe and deterministic, and hostile path names cannot be dropped, truncated or made to deny inconsistently. | SATISFIED | KEEP | RH1 §10; R1 ADM-12; all-three SAT; A22 |
| A | ADM-13 | Every changed src path must independently satisfy the applicable predicate, and one unsatisfied path denies the run. | SATISFIED | KEEP | OD1 inv4; R1 ADM-13 (#131 SAT); A9 |
| A | ADM-14 | Ignored paths inside src are in scope for the mutation inventory, but enumeration is scoped so ordinary developer checkouts do not fail on incidental OS/build artifacts. | SATISFIED | FIX_P0 | OD1 c1; R1 ADM-14 (#131 PARTIAL: ordinary checkouts fail); A10, A11, A12; P3 |
| A | ADM-15 | The mutation gate's authority is limited to the src boundary and grants nothing for tests/, scripts/ or other paths. | SATISFIED | KEEP | OD1 c2; R1 ADM-15; all-three SAT |
| A | ADM-16 | The gate emits a distinct versioned machine-readable result while the existing SOURCE-AUTH contract remains byte-compatible. | SATISFIED | KEEP | OD1 inv1; R1 ADM-16; all-three SAT |
| A | ADM-17 | A denial contributes to the single overall PASS/FAIL verdict, with no third success state and no waiver. | SATISFIED | KEEP | RH1 §11.2; OD1 inv1,5; R1 ADM-17; all-three SAT |
| A | ADM-18 | Admission is prospective only with no grandfathering, and root, goal, branch, packet and witness must agree. | SATISFIED | KEEP | OD1 boundary; OD2 c5; RH1 §2.2, §13.1; R1 ADM-18 (#131 SAT) |

## Area B. Presence vs authorization — 12 requirements

Counts: FIX_P0 2, KEEP 10. Target states: SATISFIED 11, TARGET_ONLY 1 (SRC-10).

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| B | SRC-01 | Historical presence answers provenance only and grants no write permission. | SATISFIED | KEEP | RH1 §4.1, §4.3; R1 SRC-01; all-three SAT |
| B | SRC-02 | The frozen baseline is exact string membership in the owner-authorized frozen src Git tree with its declared path count and both listing digests. | SATISFIED | KEEP | RH1 §5; R1 SRC-02; all-three SAT |
| B | SRC-03 | Baseline membership must never be inferred from wildcards, prefixes, directories, worktree or branch existence, tracked status, or main containing the path. | SATISFIED | KEEP | RH1 §5.1; R1 SRC-03; all-three SAT |
| B | SRC-04 | Before any membership decision the implementation must verify declared path count, both listing digests, EXACT_PATH_MEMBERSHIP semantics and wildcard_future_grant=false. | SATISFIED | KEEP | RH1 §5.2; R1 SRC-04; all-three SAT |
| B | SRC-05 | Post-baseline presence requires a tracked path that is an exact member of the owner-recorded observed set and whose citation resolves blob, pointer and domain. | SATISFIED | KEEP | RH1 §6; R1 SRC-05 (#130 OPERATIONAL_FAIL; #131 SAT) |
| B | SRC-06 | Domain-only matching is forbidden, so legacy broad-prefix domains such as src/gate0/ are de-authorized by design and must be documented rather than silently reintroduced. | SATISFIED | KEEP | RH1 §6.1; R1 SRC-06 (#131 SAT; A18 by-design de-auth; migration note) |
| B | SRC-07 | Cited artifacts are consumed by exact blob identity, not by a mutable branch-relative path. | SATISFIED | KEEP | RH1 §6.2; R1 SRC-07; all-three SAT |
| B | SRC-08 | No invented historical-source-extension semantics exist; unknown schema or record types and novel extension shapes deny. | SATISFIED | KEEP | RH1 §6.3; R1 SRC-08; all-three SAT |
| B | SRC-09 | Authority is read only through the resolved bootstrap/admin ref; branch-local metadata and mutable local refs are never authority. | SATISFIED | FIX_P0 | RH1 §2.1, §8.1; R1 SRC-09 (#131 PARTIAL: branch-local fallback); P1 |
| B | SRC-10 | Authorization vocabulary and historical classification remain byte-compatible with the existing contract, with both presence and current results visible. | TARGET_ONLY | FIX_P0 | RH1 §11.1-11.2; OD1 inv1; R1 SRC-10; fixture-matrix byte-compat; A18 |
| B | SRC-11 | A path satisfying neither predicate fails, and an empty derived authority set is a failure rather than a pass. | SATISFIED | KEEP | RH1 §10, §11.3; R1 SRC-11; all-three SAT |
| B | SRC-12 | dependency_authorized is a distinct predicate and can never authorize a mutation write. | SATISFIED | KEEP | EV conflict6; WDS §8; R1 SRC-12; DESIGN_DERIVED_PENDING_PUBLICATION |

## Area C. Canonical snapshots — 12 requirements

Counts: DEFER_OWNER_AUTH 1, DENY_BY_DESIGN 1, FIX_P0 1, KEEP 9. Target states: BLOCKED 1, SATISFIED 10, TARGET_ONLY 1 (WIT-05).

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| C | SNAP-01 | v2 is introduced as a prospective mutation_base_schema discriminator while the outer envelope and v1 behavior are preserved. | SATISFIED | KEEP | OD2 c1; V2D; R1 SNAP-01 (#131 SAT) |
| C | SNAP-02 | Exactly two observation types are recognized, and unknown or missing types deny. | SATISFIED | KEEP | OD2 c2-3; V2D; R1 SNAP-02 (#131 SAT) |
| C | SNAP-03 | Each task binds exactly one immutable observation record carrying commit, tree, ref, path, blob, issuer and audit time. | SATISFIED | KEEP | OD2 c4; V2D; R1 SNAP-03 (#131 SAT) |
| C | SNAP-04 | Observation identity is authenticated from a fixed trusted bootstrap commit/tree with verified blob identity, not from a declarative ref string. | SATISFIED | FIX_P0 | OD2; V2D; RH1 §6.2, §7.1; R1 SNAP-04 (#131 PARTIAL: declarative ref; probe I8 admitted repointed origin/main); P1 |
| C | SNAP-05 | observed_at is audit-only; no hard-coded date is accepted and a counterfeit observation is rejected. | SATISFIED | KEEP | OD2 c4; V2D test3; R1 SNAP-05 (#131 SAT) |
| C | SNAP-06 | CANONICAL_REF_SNAPSHOT admission requires base fields to equal the observed commit, and root_base is never inferred. | SATISFIED | KEEP | OD2; V2D; R1 SNAP-06 (#131 SAT) |
| C | SNAP-07 | The local commit/tree must resolve, verify ancestry to the consuming HEAD, and refuse conflicting observations. | SATISFIED | KEEP | OD2; V2D; R1 SNAP-07 (#131 SAT) |
| C | SNAP-08 | Ref advancement must neither silently rebind nor invalidate a pinned observation. | SATISFIED | KEEP | OD2 c6; V2D; R1 SNAP-08 (#131 SAT; carry probe I3 equivalence) |
| C | SNAP-09 | ACCEPTED_DEPENDENCY_SNAPSHOT admission requires a positively authenticated accepted-decision; ordinary PR or repository state never qualifies. | SATISFIED | DENY_BY_DESIGN | OD2 c3; V2D; WDS §6; R1 SNAP-09 (#131 hard deny); I2 |
| C | SNAP-10 | An acceptance record must pin issuer, decision, candidate, scope, path, blob and no-revocation, and no synthetic merge base may be manufactured. | BLOCKED | DEFER_OWNER_AUTH | V2D type2; WDS §6; R1 SNAP-10 (MAINTAIN_DENY; design shape for future Owner authorization only) |
| C | SNAP-11 | v1 schema, packets and behavior are preserved with explicit fail-closed v1/v2 version dispatch. | SATISFIED | KEEP | OD2 c5; V2D test1-2; R1 SNAP-11 (#131 SAT) |
| C | SNAP-12 | Presence, current-write and dependency-base acceptance are independent predicates. | SATISFIED | KEEP | WDS §1, §8; V2D; R1 SNAP-12; DESIGN_DERIVED_PENDING_PUBLICATION |

## Area D. Owner Witness — 14 requirements

Counts: DEFER_OWNER_AUTH 7, DENY_BY_DESIGN 1, FIX_P0 1, FIX_P1 1, KEEP 4. Target states: BLOCKED 7, PARTIAL 1, SATISFIED 6.

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| D | WIT-01 | The Owner holds an Ed25519 key unavailable to Admin, agents, worktrees and CI. | BLOCKED | DEFER_OWNER_AUTH | WDS §2; OW decision1; R1 WIT-01; WIT-14 (no real key generation this epoch) |
| D | WIT-02 | The verification-key root is independently Owner-approved outside Admin write scope, or the verifier reports TRUST_ANCHOR_INDEPENDENCE_BLOCKED and may not claim live trust. | BLOCKED | DEFER_OWNER_AUTH | WDS §2; OW decision2; R1 WIT-02 (#132 MISSING: caller-asserted anchor); A6w |
| D | WIT-03 | Consumer Intent is non-circular, JCS SHA-256 bound, and is not itself a grant. | SATISFIED | KEEP | WDS §4; OW decision3; R1 WIT-03 (#132 SAT helper) |
| D | WIT-04 | Signed bytes are exact and domain-separated, Ed25519 is raw, the envelope is closed, and key_id is trusted. | SATISFIED | KEEP | WDS §3; R1 WIT-04 (#132 SAT helper; DESIGN_DERIVED_PENDING_PUBLICATION) |
| D | WIT-05 | Admission parses strict JSON (no duplicate keys, NaN/Infinity, lone surrogates, non-UTF-8 or oversize) and RFC 8785 JCS with UTF-16 key order on the verifier admission path itself. | TARGET_ONLY | FIX_P0 | WDS §3; R1 WIT-05 (#132 strict parser exists but is not on verifier admission path); U6c/U6d; P6 |
| D | WIT-06 | The signed decision schema is closed and fully signed, and decision_id cannot be reused or silently superseded. | PARTIAL | FIX_P1 | WDS §4; R1 WIT-06 (#132 PARTIAL: supersession unread); probe D |
| D | WIT-07 | The checkpoint chain enforces monotonic version, hash linkage, roles, windows, revocation and offline age against a trusted clock and floor. | BLOCKED | DEFER_OWNER_AUTH | WDS §5; R1 WIT-07 (#132 PARTIAL: caller-supplied floor, no protected clock) |
| D | WIT-08 | The highest checkpoint persists outside Admin-writable state and rotation continuity is enforced. | BLOCKED | DEFER_OWNER_AUTH | WDS §5; R1 WIT-08 (#132 MISSING: no persisted floor outside Admin state) |
| D | WIT-09 | Acceptance must deny when no trustworthy clock or protected state is available. | BLOCKED | DEFER_OWNER_AUTH | WDS §5; R1 WIT-09 (#132 PARTIAL; converged live arm must stay DENY) |
| D | WIT-10 | Verification follows a required order including trusted verifier identity and live packet/slot/writer binding. | SATISFIED | KEEP | WDS §6; R1 WIT-10 (#131 base + #132 helper composition) |
| D | WIT-11 | Unavailable source, mismatch or stale trust fails closed with no silent downgrade. | SATISFIED | KEEP | WDS §6; R1 WIT-11; all-three SAT |
| D | WIT-12 | Replay and single-use semantics hold, with idempotent same-tuple revalidation and no double consumption. | BLOCKED | DEFER_OWNER_AUTH | WDS §7; R1 WIT-12 (#132 PARTIAL: replay accepted twice); probe D |
| D | WIT-13 | Trusted verifier code is independently integrity-verified, and Admin can neither sign as Owner nor alter trusted code. | BLOCKED | DEFER_OWNER_AUTH | WDS §2, §7; R1 WIT-13 (#132 PARTIAL: exec_module from mutable worktree) |
| D | WIT-14 | Accepted-dependency acceptance remains an unconditional fail-closed denial with synthetic-only tests and no real key, anchor or acceptance in this epoch. | SATISFIED | DENY_BY_DESIGN | OW boundaries; WDS §1, §8; P3; R1 WIT-14; I2, F |

## Area E. Fail-closed semantics — 7 requirements

Counts: FIX_P0 5, KEEP 2. Target states: SATISFIED 4, TARGET_ONLY 3 (FAIL-01, FAIL-06, FAIL-07).

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| E | FAIL-01 | The source-boundary check denies on every enumerated malformed, unresolvable or ambiguous condition rather than silently passing. | TARGET_ONLY | FIX_P0 | RH1 §11.3; R1 FAIL-01; resolves F1/H2/M1 before integration; P0 umbrella |
| E | FAIL-02 | An empty derived authority set fails, and the overall result is only PASS or FAIL. | SATISFIED | KEEP | RH1 §11.2, §11.3; R1 FAIL-02; all-three SAT |
| E | FAIL-03 | The verifier performs no network access, always reports REMOTE_FRESHNESS=NOT_OBSERVED, and reports the exact admin SHA and consumed digests. | SATISFIED | KEEP | RH1 §8.2, §12; R1 FAIL-03; all-three SAT |
| E | FAIL-04 | Git failure denies, and hostile or malformed path data cannot be silently dropped, truncated or skipped. | SATISFIED | FIX_P0 | RH1 §10; OD1 inv4; R1 FAIL-04 (#131 PARTIAL); A22; P2 |
| E | FAIL-05 | No waiver, suppression, shadowed test or weakened guard may turn a candidate green, and exit-1 is never reported as pass. | SATISFIED | FIX_P0 | RH1 §11.3; ER; EV boost08; R1 FAIL-05 (#131: 155 defs/141 unique, 3 weakened guards); H1 |
| E | FAIL-06 | v2, observation and decision handling denies on malformed, unknown or unverifiable trust with no fallback. | TARGET_ONLY | FIX_P0 | WDS §6; V2D; OD2; R1 FAIL-06 (#131 kept with #132 strictness); U6c/U6d; P6 |
| E | FAIL-07 | A stale, concurrent or corrupt administrative record stops only its own authority scope, and unrelated failures remain independently visible. | TARGET_ONLY | FIX_P0 | SEQ stop boundaries; EV boost08; R1 FAIL-07 (#131 PARTIAL; design-derived P0 hardening candidate) |

## Area F. Authority boundaries — 5 requirements

Counts: DEFER_OWNER_AUTH 1, KEEP 4. Target states: BLOCKED 1, SATISFIED 4.

| area | requirement_id | invariant statement | target state | convergence action | evidence anchor |
|---|---|---|---|---|---|
| F | BND-01 | OD1 permits planning only; any edit requires a separate exact-path current-write grant held by one writer, which no candidate can satisfy by code. | BLOCKED | DEFER_OWNER_AUTH | OD1 authorization boundary; R1 BND-01 (PROCESS_DECISION; single-writer grant required before integration) |
| F | BND-02 | OD2 ratifies design only and authorizes no active write grant or PR merge. | SATISFIED | KEEP | OD2 status boundaries; R1 BND-02; all-three SAT |
| F | BND-03 | OW approves no real key provisioning, dependency acceptance or trust writes, and independence remains NOT_OBSERVED. | SATISFIED | KEEP | OW boundaries; R1 BND-03; report TRUST_ANCHOR_INDEPENDENCE_BLOCKED |
| F | BND-04 | Design text, wire format, plans and repository docs are not authority. | SATISFIED | KEEP | OW/OD2/OD1/EV/SEQ closing; R1 BND-04; all-three SAT |
| F | BND-05 | The bootstrap ref is a frozen constant with no CLI or environment override, and historical reports are never treated as fresh measurements. | SATISFIED | KEEP | RH1 §8.1; AGENTS.md 13/18; R1 BND-05; re-verify freshness at integration |

## P0 acceptance-test mapping

Every FIX_P0 requirement is covered below. `P5` is flagged `AMBIGUOUS` because the frozen 68-row matrix has no dedicated candidate-content requirement; it is a P0 hardening obligation, not a new ID. `P0-X1`/`P0-X2` carry the two R1 convergence_design P0 items not in the Lead P1–P6+H1 shorthand.

| P0 fix | invariant IDs covered | required behavioural probe |
|---|---|---|
| P1 immutable provenance | SNAP-04, ADM-04, SRC-09 | Resolve the canonical admin ref to an exact commit/tree and verify blob identity; forbid caller/branch-local/mutable local-ref trust. Probes: I8 (repoint refs/remotes/origin/main -> must DENY), A5 (unauthorized commit + repointed origin/main -> DENY), A6 (copied-writer identity -> DENY by packet binding), A24 (no-root canonical-main run has a defined and matching PASS/FAIL). |
| P2 exhaustive inventory | ADM-11, FAIL-04 | Cover every changed-src class with index-flag detection: committed, staged, unstaged, created, deleted, renamed both sides, intent-to-add, untracked, ignored, skip-worktree, assume-unchanged. Probes: A1, A2 (index-flag edits must DENY), A8 (rename destination visible), A16 (add -N), A22 (hostile path bytes), A3/A4/A23 (nested repo, gitlink, new submodule). |
| P3 ignored-artifact scope | ADM-14 | Scope ignored-path enumeration to the mutation inventory and exclude deterministic VCS/OS/build artifacts; prove ordinary checkouts pass. Probes: A10 (ignored pyc inside domain), A11 (ignored .DS_Store outside domain), A12 (ordinary checkout after Python/Finder) on a real checkout. |
| P4 exact path/domain | ADM-06 | Reject recursive /** and any prefix/wildcard grant, honour product_paths, and remove the legacy tests/-only expansion. Probes: A7 (recursive src/gate0/** + path not in product_paths -> DENY), A18 (legacy trailing-slash domain classification is by-design exact), path with adjacent prefix/sibling name -> DENY. |
| P5 candidate content/symlink | AMBIGUOUS (no dedicated requirement row; hardening covered by ADM-13 and FAIL-01) | Bind candidate content for authorized paths: reject merge-conflict markers and symlinks whose targets escape the repository, or record an explicit accepted residual risk with rationale. Probes: A13 (conflict markers committed into authorized src file), A15 (symlink to /etc/hosts at authorized path), F7. AMBIGUOUS because the 68-row R1 matrix has no atomic requirement for candidate content binding; it is a P0 hardening obligation, not an invented ID. |
| P6 strict JSON | WIT-05, FAIL-06 | Embed the strict JSON/JCS parser and closed observation schema in the verifier SOURCE-AUTH block itself (not exec_module of a mutable helper); reject dependency fields on the observation side. Probes: U6c/U6d (type:object non-dict, type:null -> DENY), duplicate keys / NaN / Infinity / lone surrogates / >1 MiB / non-UTF-8 -> DENY, RFC 8785 JCS vectors, M1 (dependency fields in canonical observation -> DENY). |
| H1 test integrity | FAIL-05 | Restore the 3 weakened guard assertions (contiguity/ordinal check, branch negative recheck, network-ban regex) and delete the 14 shadowed duplicate test definitions; add a duplicate-test-name integrity check. Probe: H1 (155 defs / 141 unique must become defs == unique and the restored guards must fail on the pre-fix behavior). |
| P0-X1 per-amendment blast-radius isolation (R1 convergence_design.p0_fixes) | FAIL-07 | One stale/corrupt amendment must deny only its own record scope; unrelated verifier failures remain independently visible with distinct reasons. Probe: stale-amendment fixture plus an independent unrelated failing check in the same run. |
| P0-X2 frozen-corpus end-to-end conformance and SOURCE-AUTH byte-compat (R1 convergence_design.p0_fixes) | SRC-10; umbrella FAIL-01; carries SNAP-08 probe I3 | Frozen 44-slot manifest from a 621385b4 clone: positive admission, unauthorized file, accepted-dependency deny and stale amendment in one e2e test; diff SOURCE-AUTH output against main on a fixture matrix; carry the I3 pinned-observation equivalence probe. |

Coverage check: all 13 FIX_P0 requirement IDs are mapped here exactly once (P1:3, P2:2, P3:1, P4:1, P6:2, H1:1, P0-X1:1, P0-X2:2); P5 maps zero IDs by design because it is AMBIGUOUS in the frozen requirement set. Remaining 42 KEEP, 2 FIX_P1, 9 DEFER_OWNER_AUTH and 2 DENY_BY_DESIGN rows need no P0 probe.

## Matrix summary (10 lines)

1. 68 R1 requirements preserved exactly once: A=18, B=12, C=12, D=14, E=7, F=5.
2. Actions: 42 KEEP, 13 FIX_P0, 2 FIX_P1, 9 DEFER_OWNER_AUTH, 2 DENY_BY_DESIGN.
3. Target states for the **full proposal**: 51 SATISFIED, 6 TARGET_ONLY (ADM-06, SRC-10, WIT-05, FAIL-01, FAIL-06, FAIL-07), 2 PARTIAL (ADM-05, WIT-06), 9 BLOCKED. As-built for the frozen candidate: see the section below.
4. FIX_P0 (13): ADM-04, ADM-06, ADM-11, ADM-14, SRC-09, SRC-10, SNAP-04, WIT-05, FAIL-01, FAIL-04, FAIL-05, FAIL-06, FAIL-07.
5. DEFER_OWNER_AUTH (9): SNAP-10, WIT-01, WIT-02, WIT-07, WIT-08, WIT-09, WIT-12, WIT-13, BND-01.
6. BLOCKED live trust anchor: WIT-01, WIT-02, WIT-08 (independent Owner key/anchor/floor) and WIT-13 (verifier integrity).
7. BLOCKED accepted-dependency acceptance: SNAP-10, while SNAP-09 and WIT-14 remain DENY_BY_DESIGN hard denials this epoch.
8. BLOCKED exactly-once consumption: WIT-12; BLOCKED protected clock/persisted floor: WIT-07, WIT-09.
9. BLOCKED single-writer integration grant: BND-01; DENY_BY_DESIGN preserved: SNAP-09, WIT-14.
10. No candidate merges: #131 tree is the base, #132 stays a synthetic harness, #130 selected behavior only; live Owner-trust claim stays NOT_OBSERVED/BLOCKED.

## As-built status of the frozen candidate (`1bf4b71c6`)

The frozen candidate implements **P1, P2, P3 and H1 only**. Its actual invariant state,
measured by the independent Cycle-6 review (`artifacts/frozen-review.md`):

| FIX_P0 item | rows | as-built |
| --- | --- | --- |
| P1 immutable provenance | SNAP-04, ADM-04, SRC-09 | CLOSED (v1 ref resolved to commit+tree; no-root base from digest-bound agreeing pins; A5/A24/A5d now deny) |
| P2 exhaustive inventory | ADM-11, FAIL-04 | CLOSED (index-flag blind spot denied; A1/A2 now deny; rename/untracked/deleted/staged/ignored covered) |
| P3 ignored-artifact scope | ADM-14 | CLOSED as regression guard (behavior already correct on #131) |
| H1 test integrity | FAIL-05 | CLOSED (14 shadowed duplicates removed, no unique coverage lost; 3 guards restored to >= `main` strictness) |
| P4 exact path/domain | ADM-06 | **TARGET_ONLY — not implemented** |
| P5 content/symlink safety | (AMBIGUOUS; FAIL-01 umbrella) | **TARGET_ONLY — not implemented** |
| P6 strict JSON | WIT-05, FAIL-06 | **TARGET_ONLY — not implemented** |
| P0-X1 per-record isolation | FAIL-07 | **TARGET_ONLY — not implemented** |
| P0-X2 frozen-corpus e2e + byte-compat | SRC-10 | **TARGET_ONLY — not implemented** |
| umbrella fail-closed | FAIL-01 | **TARGET_ONLY — partial progress only** |

As-built counts over the 68 rows: 45 SATISFIED (all KEEP rows, the four closed FIX_P0
groups above, and the 2 DENY_BY_DESIGN rows), 6 TARGET_ONLY, 2 PARTIAL, 9 BLOCKED,
6 remaining FIX_P0 rows open. Anything not listed as CLOSED above must be treated as an
open P0 gap when deciding whether the candidate is integration-ready.

## Unresolved / AMBIGUOUS notes

- **P5 candidate content/symlink — AMBIGUOUS:** no atomic requirement row in the frozen 68; A13 (conflict markers) and A15 (escaping symlink) were `ACCEPTED` on #130/#131 measurement, so the convergence design makes content binding a P0 item. It must not be tracked as a requirement ID until the Owner publishes one.
- **WIT-07 / WIT-09 floor+clock:** the checkpoint-chain validation is helper-KEEP, but a persisted floor and protected clock are Owner-authority blockers; the live arm must remain `DENY` (WIT-09).
- **FAIL-07** is `DESIGN_DERIVED_PENDING_PUBLICATION`; R1 removed it from the hard #131 gate but retained it as a P0 hardening candidate, hence FIX_P0 here with the authority caveat preserved in matrix.json.
- **BND-01** is process-level: no code can satisfy a single-writer grant; it is BLOCKED on Owner issuing the exact grant before any integration edit.

## Provenance and non-actions

Derivation was read-only analysis. Inputs: `/tmp/vip-r1/{DECISION_MATRIX.json, FINAL_REPORT.md, EVIDENCE_LOG.md, SIX_CYCLE_REFINEMENT.md, LANE_CONTRACT.md}` and frozen spec RH1. The derivation itself edited no repository file; the documents were later published as review artifacts by this Goal (see AUTHORITY_STATUS.md); no PR merged/closed; no canonical-main change; no Owner key, network, or protected-media action. R1 SHA anchors: main `17edacbe`, #130 `a7f72367`, #131 `9715d57f`, #132 `0edb12ad`, protected bootstrap `621385b4`.

