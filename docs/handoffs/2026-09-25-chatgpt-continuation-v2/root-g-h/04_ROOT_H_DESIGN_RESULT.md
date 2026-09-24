Verification complete. All evidence gathered — no repository mutations made.

---

# ROOT H — WORKSPACE VERIFIER AUTHORIZATION — DESIGN

## PREFACE: VERIFIED AUTHORITY FACTS

| Artifact | Expected | Observed | Result |
|---|---|---|---|
| Root-H base / worktree / main HEAD | `d3b477db…` | `d3b477db97541d7cd2775e7c42381eb4875de519` | ✅ |
| `scripts/verify-workspace.sh` blob | `7b681fd6…` | `7b681fd60408b39b48f15f148e4247a142865b20` | ✅ |
| task-packet blob | `eca71aaf…` | `eca71aaf386be165f0ead53b855eb45d681e37fb` | ✅ |
| authority v2 blob | `ce93a736…` | `ce93a736295da7154bb1052fe4a3d3fec3ea07cc` | ✅ |
| admin head (local + remote) | `a7778985…` | `a7778985e69604ddbe5b54830765af6adcd77d42` | ✅ |
| `resource-policy-v4.yaml` blob | `f3def716…` | `f3def71662197d6699714ecba1b7561e6b97263e` | ✅ |

**Five load-bearing facts I established by command, not by prose:**

1. **The H worktree carries zero `.orchestration/` metadata.** H-Q2 is a live, not hypothetical, condition.
2. **`.orchestration` is branch-divergent, not merely absent.** At `main`: 1 file. At `bootstrap`: 28. At `semantic-core`: 18. `editorial-pipeline`: 20. `gate2-reliability`: 22. `gate1-framework`: 3. Manifest snapshots carry **4, 4, 4, and 8** root slots with **24 vs 44** top-level keys. Any design that reads the *local* manifest reads a different, smaller authority set per branch.
3. **`bootstrap` is not a descendant of `main`.** Merge-base `b54f6e2d`; `main` advanced to `d3b477db` independently. Admin lineage and product lineage are siblings.
4. **`exclusive_write_paths_or_domains` is uniformly present on all 8 slots** — the only authority field that is. G/H additionally carry explicit `implementation_authorized: false`.
5. **The decisive gap:** of the 88 `src/**` files at main, **75 are covered by a declared write domain and 12 are not.** The 12 are all `src/vip_fvs/**`, introduced by owner commit `4c4d224a` ("integrate verified real-source FVS milestone surface", 2026-09-22) — a **pre-portfolio** authority lineage that no `.orchestration` artifact records.

Confirmed staleness timeline: the boundary check entered at `496551c0` (2026-09-12) when only `src/README.md` + `src/gate0/**` existed; `src/gate3` and `src/vip_fvs` arrived at `4c4d224a` (2026-09-22), **ten days later and never reconciled**.

Live baseline on the H worktree (exit 1, 4 independent failures): `branch is not main`, `reference-pack integrity`, `prototype .env.local`, `unexpected source file … src/vip_fvs/real_receipt.py`.

---

## STATUS

```
STATUS=NEEDS_ARCHITECTURE_REVIEW
ROOT_H_BASE_VERIFIED=YES (d3b477db97541d7cd2775e7c42381eb4875de519)
VERIFIER_BLOB_VERIFIED=YES (7b681fd60408b39b48f15f148e4247a142865b20)
```

**Why `NEEDS_ARCHITECTURE_REVIEW` and not `DESIGN_READY_FOR_OWNER_REVIEW`:** the design itself is complete and fail-closed, but I found a condition the root must not paper over — **12 already-integrated `src/vip_fvs/**` files have no positive implementation authority in any existing artifact**, and **two completed roots (B, C) plus two owner-recorded roots (E, F) carry no machine-readable implementation-authority marker**. The design can define a sound algorithm over these artifacts; it cannot *self-authorize* the resolution. Per the task packet's own rule, that is an architecture/owner review condition, not a design-ready condition.

```
ARCHITECTURE_CLASSIFICATION=BOUNDED
```

Bounded, because the algorithm is a small deterministic derivation over **already-existing** artifacts and the verifier edit plus its test remain a small surface. The B/C/E/F marker gap is an **authority-content** gap that `implementation_authorized`-style amendments can close, not a missing governance *mechanism*. Contingency: if the owner elects to satisfy H-Q2 with a main-resident declaration instead of a pinned admin ref, this reclassifies to `ARCHITECTURAL` per the task packet's explicit rule.

---

## H_Q1_RECOMMENDATION

**A deterministic composition of existing authority artifacts, canonically rooted at the bootstrap admin authority ref.**

Derivation chain — every link is machine-readable, existing, and digest-checkable:

```
(1) bootstrap admin ref            execution/…/bootstrap
      └─ anchor manifest.json      .orchestration/portfolios/<pid>/manifest.json
(2)   ├─ owner_authorization_ref ──┐
      └─ per-slot authorization_ref ┤
(3)        └─ authority record(s)  authority/root-expansion-authorization-*.json
              └─ roots[] listed WITH authorized_scope | reserved_product_paths
(4)   └─ exclusive_write_paths_or_domains[]   ← SOLE source of write domains
(5)   └─ implementation predicate  ── design-only flag / explicit false ⇒ EXCLUDED
```

Rule: **a source path is authorized iff it matches a declared write domain belonging to a root that (a) appears in an authority record reachable from the anchor manifest, and (b) is not design-only and does not carry `implementation_authorized: false`.**

`reserved_product_paths` / `reserved_new_test_paths` are **never** inputs to step (4). That single exclusion is what keeps G/H non-writable.

**H_Q1_REJECTED_ALTERNATIVES**

| Option | Rejected because |
|---|---|
| **A. Portfolio manifest alone** | Authoritative for domains but **branch-divergent**: 4/4/4/8 slots across branches. A local read silently narrows or widens authority. Retained *only* behind a pinned resolver. |
| **B. Root task packets** | Not a domain source at all (they echo the manifest); **packets for G/H exist only on bootstrap**, and product branches carry packets for *other* roots (D has one, `gate1-framework` has zero). Self-declaration risk: a branch could carry a packet claiming domains. |
| **C. Owner authority records alone** | **Structurally incomplete.** v1 covers D/E/F only; v2 covers G/H only; G0/B/C appear in *no* record. Neither record declares write domains (`roots[]` has `authorized_scope`, not path arrays) — a record alone cannot authorize a path. |
| **D. New explicit verifier declaration** | Rejected as a *displacement*: a hand-maintained allowlist is the bug being fixed — it re-encodes authority and drifts exactly as the current list drifted. Also directly discouraged by the task packet ("do not invent a new governance manifest"). Admissible only as a **derived, digest-pinned projection** of (1)–(4), never as an independent source. |
| **E. "Whatever exists is authorized"** | Explicitly prohibited; auto-authorizes attacker-created paths. |

---

## H_Q2_RECOMMENDATION

**Resolve authority from the pinned bootstrap admin ref via local Git object lookup, with digest verification. No network. No branch-local fallback.**

Resolution order, all offline:

1. Named ref present locally? → else `FAIL(AUTHORITY_REF_UNAVAILABLE)`.
2. `git rev-parse <admin-ref>^{commit}`; read `manifest.json` blob; compare to pinned digest.
3. `admin_base_sha` in the authority record must match the recorded bootstrap lineage; `owner_authorization_ref` must resolve to a blob present at that ref.
4. Build the effective domain set; anchor it to the exact `(ref → commit → blob)` triple as reported evidence.

Name the ref, never the raw SHA, as the default. A raw-SHA pin is *less* safe here: it freezes authority and silently goes stale the moment the owner amends it — the exact failure that produced the current stale allowlist.

**H_Q2_FAIL_CLOSED_LOOKUP_SEMANTICS**

All of the following produce a **FAIL with a distinct reason code**, never a pass-by-omission:

| Condition | Result |
|---|---|
| admin ref absent locally | `FAIL(AUTHORITY_REF_UNAVAILABLE)` |
| ref resolves, manifest blob raises no error | proceed |
| blob SHA ≠ pinned digest | `FAIL(AUTHORITY_DIGEST_MISMATCH)` |
| manifest malformed / unparseable JSON | `FAIL(AUTHORITY_MALFORMED)` |
| `owner_authorization_ref` missing at ref | `FAIL(AUTHORITY_RECORD_UNRESOLVED)` |
| `admin_base_sha` inconsistency | `FAIL(AUTHORITY_LINEAGE_MISMATCH)` |
| authority schema unknown/newer | `FAIL(AUTHORITY_SCHEMA_UNSUPPORTED)` |
| zero domains derived | `FAIL(AUTHORITY_EMPTY)` — never "allow nothing but pass" |
| domain set shrinks vs. prior run | report + `FAIL(AUTHORITY_REGRESSION)` if unexplained |
| **local `.orchestration` present and disagrees** | pinned ref **wins**; divergence reported as `WARN(AUTHORITY_LOCAL_DIVERGENCE)` |

Network is never attempted. A missing ref is an operator fetch, not a verifier action.

**H_Q2_REJECTED_ALTERNATIVES**

| Option | Rejected because |
|---|---|
| **Branch-local authority** | The dangerous one. Manifests and packets **are** copied into branches (D, gate2, semantic-core carry partial sets) — and H was created *without* them. A local-read design would authorize a narrower set on H and a *different* set on D. Fail-open-by-drift. |
| **Raw pinned SHA only** | Object exists locally, no network — but freezes authority and goes stale silently on amendment. |
| **Pinned remote fetch** | Verifier must not depend on network; violates H prohibitions (`no gh/network changes`). |
| **Environment/argument-supplied ref** | Useful *as an override for testing*, unsafe as the sole source: caller injects authority. Admissible only as a non-default override with digest still verified. |
| **Canonical-main resident declaration** | `main` has no `.orchestration` portfolio metadata (1 unrelated file) and main integration is owner-gated for all roots. Would require a main mutation H is explicitly forbidden. |
| **New shared governance artifact** | Rejected as unnecessary — and required to be justified, not assumed. |

---

## H_Q3_DISPOSITION

```
H_Q3_DISPOSITION=OUT_OF_SCOPE_INFORMATIONAL
```

Determined by reading the verifier, not by inference: **nothing in the source-boundary logic reads `README.md` or `src/README.md`.** The boundary check is lines 244–255 — a literal `find` with two hard-coded `! -path` exclusions. The only README-touching check is the unrelated lifecycle assertion at line 115, which matched and **PASSED** on the live run.

`src/README.md` is 5 lines asserting "production source is intentionally absent during Phase 0"; `README.md` says `src/` "remains intentionally empty of production implementation." Both are false at `main` (88 files). But correcting them changes **no** verifier outcome.

∴ `REQUIRED_FOR_H` = **no**. `SEPARATE_ENABLE_RECONCILIATION` is the correct future home, filed independently. Neither file is touched here.

---

## AUTHORITY_PRECEDENCE_MODEL

Strict partial order, evaluated highest-first:

```
1. OWNER AUTHORITY RECORD reachable from anchor manifest   (owner intent)
2. ANCHOR MANIFEST slot write-domain declaration           (domain scope)
3. per-root implementation predicate                       (gate on 2)
4. reservations                                            (NOT authority)
```

Failure of a higher level is **not** rescued by a lower one. If (1) is unreachable, no domain from (2) is authorized. If (3) denies, (2)'s domains are inert.

Six owner states are modelled as **distinct and non-substitutable**:

| State | Artifact evidence | Authorizes source writes? |
|---|---|---|
| reservation | `reserved_*_paths` + `reservations_are_reservations_only: true` | **No** |
| design authority | `DESIGN_PHASE_AUTHORIZED: true` | No |
| materialization authority | `MATERIALIZATION_AUTHORIZED: true` | No |
| **implementation authority** | `implementation_authorized` not false **AND** owner-record root listing | **Yes — sole source** |
| main integration authority | `CANONICAL_MAIN_INTEGRATION_AUTHORIZED: false` | No |
| Gate promotion authority | `GATE_PROMOTION_AUTHORIZED: false` | No |

Explicitly **not** sufficient alone: branch existence, worktree existence, reserved path, task-packet existence, manifest root slot, `launch_state: READY`, path existence in tree.

---

## PATH_MATCHING_MODEL

**Domain normalization.** Trailing `/` ⇒ recursive subtree. Trailing `/**` ⇒ identical to trailing `/`. Literal basename ⇒ exact path only. Prose suffix (`" if justified"`) ⇒ stripped, then matched; the conditionality is recorded as `CONDITIONAL_DOMAIN` and does not itself authorize.

**Candidate normalization.** Repo-relative; reject any `..` segment, absolute path, or leading `/`; canonicalize separators; **refuse to follow symlinks**; reject any path whose real target escapes the worktree root.

**Exact-segment matching, never string prefix.** A domain matches path `p` iff `p == domain` or `p.startswith(domain + "/")`. This makes `src/gate1/**` ≠ `src/gate1evil/**` structurally, not by care.

**Precedence.**
- Most-specific match wins (longest domain, then literal over glob).
- Domains from **different** roots that both match one path ⇒ `FAIL(PATH_OWNERSHIP_CONFLICT)` — the disjointness invariant is enforced, not assumed.
- A single root's own overlapping domains ⇒ union, no conflict.
- Historical/terminal roots: domains remain *consultable* for already-present files but grant **no new write authority** — a present path from a completed root is reported `AUTHORIZED_HISTORICAL` so the provenance is visible.

**Enumeration source.** Replace `find … -print -quit` with the full set of candidate paths from `git ls-files src` ∪ `git ls-files --others --exclude-standard src`, reporting **every** unauthorized path. The current check's first-match `-quit` is (a) non-deterministic — it currently reports `src/vip_fvs/real_receipt.py` on this host although `find`'s order is inode-dependent — and (b) hides 51 of 52 violations. Verdicts become deterministic and complete.

---

## DESIGN_ONLY_ROOT_BEHAVIOR

G and H are **fully inert** as authority sources:

- `implementation_authorized: false` and `design_phase_only: true` in both manifest slots **and** both task packets ⇒ the implementation predicate denies.
- Their entries appear in **no** `exclusive_write_paths_or_domains` (both are `[]`).
- `reserved_future_product_paths` is **excluded from the derivation by construction**, so H's `scripts/verify-workspace.sh` reservation and G's `src/vip_fvs/real_source_service.py` / `real_plan.py` reservations cannot leak write authority.
- G's reserved paths are additionally **byte-identical** to the blobs G's own record declares (verified: `7840268a…`, `02a5798d…`) — inherited from the pre-portfolio lineage, not written by G.
- G's `explicitly_not_reserved_and_not_editable` (`src/gate3/**`, Gate-0/1/2 paths) is honoured as a **second, stricter** exclusion that composes with the primary rule.

Promotion is a single, explicit, owner-authored change to the authority record — never an emergent side effect of a path existing.

---

## PROPOSED_FUTURE_WRITE_DOMAIN

```
H implementation writes (all currently UNRESERVED — owner must allocate):
  scripts/verify-workspace.sh                     [reserved to H; implementation not yet authorized]
  tests/scripts/test_verify_workspace_source_authorization.py   (new; NOT reserved, NOT created)
  reference-pack? NO.  docs? NO.  main? NO.  sibling roots? NO.
```

The authorization table itself should be **embedded as structured data inside the verifier** (or its adjacent test fixture) rather than a new repo-root config file, precisely because `"a new shared authorization manifest"` and `"a new repo-root configuration file"` are listed in the task packet as *not yet authorized*. Embedding keeps the change inside the already-reserved path.

---

## PROPOSED_FUTURE_TEST_SURFACE

Described only — **nothing created**.

| # | Test | Expectation |
|---|---|---|
| 1 | `src/gate0/**` present | accepted (owner-authorized) |
| 2 | `src/gate3/**` present | accepted via Root D domain |
| 3 | `src/vip_fvs/editorial_plan.py` present | accepted via Root D |
| 4 | `src/gate1/**` fixture | refused — E has domains but no implementation authority |
| 5 | `src/gate2/**` fixture | refused — same |
| 6 | G/H reserved paths as *authority* | **refused** — reservation ≠ authority |
| 7 | `src/random/**` | refused |
| 8 | authority JSON malformed / truncated | fail closed, no partial authority |
| 9 | authority ref absent | `FAIL(AUTHORITY_REF_UNAVAILABLE)` |
| 10 | manifest blob digest altered | `FAIL(AUTHORITY_DIGEST_MISMATCH)` |
| 11 | packet/manifest from a different `portfolio_id`/`root_id` | refused |
| 12 | branch carrying another root's packet | cannot self-authorize |
| 13 | `src/gate1evil/` vs `src/gate1/**` | prefix-confusion refused |
| 14 | `../` and absolute path | refused |
| 15 | symlink escaping worktree | refused / not followed |
| 16 | stale local manifest vs pinned ref | pinned wins; divergence warned |
| 17 | submission condition | branch≠main, reference-pack, `.env.local`, remote checks each still FAIL **independently** |
| 18 | `git ls-files` vs worktree-only path | both enumerated |

**Minimum future test/write paths:** one verifier path + one test module. No fixture directory tree is required; cases are synthesizable in-memory or as temp trees.

---

## NEW_SHARED_GOVERNANCE_ARTIFACT_REQUIRED

```
NEW_SHARED_GOVERNANCE_ARTIFACT_REQUIRED=NO
```

No new canonical/shared governance surface is needed. The design consumes: the bootstrap admin ref, `manifest.json`, the two existing authority records, and existing per-root write-domain declarations — all already present and digest-verifiable at `a7778985`.

A **derived, digest-pinned authorization table** is needed inside the verifier, but it is a *projection*, not a governance source: it holds no authority of its own. If the owner prefers to satisfy H-Q2 via a main-resident declaration instead of the pinned admin ref, this answer flips to **YES** and classification flips to `ARCHITECTURAL`.

---

## PRODUCED_CONTRACT_DELTA_CANDIDATES

1. **New verifier CLI surface** `--authority-ref <ref>` (default: bootstrap admin ref). Additive; existing `--require-pushed` and no-arg contract preserved.
2. **New verifier output vocabulary** — machine-checkable reason codes (`AUTHORITY_REF_UNAVAILABLE`, `AUTHORITY_DIGEST_MISMATCH`, `PATH_OWNERSHIP_CONFLICT`, `AUTHORIZED_HISTORICAL`, …). New *reported* contract.
3. **Enumeration contract change** — `find … -quit` → complete `git ls-files` union. Changes the failure-message shape (one path → all paths) and the per-run count.
4. **`AUTHORIZED_HISTORICAL`** introduces a third verdict between pass and fail for present-but-terminal-root paths.
5. **Implicit dependency:** the verifier now requires the bootstrap admin ref to be fetched locally. This is a genuine new runtime precondition for the verifier — the most consequential delta, and a decision the owner should ratify explicitly.
6. **Unchanged surfaces (must remain byte-identical):** branch==main, reference-pack integrity, prototype `.env.local`, remote/default-branch, secret scan, memo counts, sha256 report integrity.

---

## SIX_CYCLE_SUMMARY

**Cycle 1 — Current check semantics.** Builder mapped all 280 lines into six independent regions. Critic separated: *source authorization* (lines 244–255, the **only** Root-H target), *branch==main* (line 70), *reference-pack integrity* (lines 147–157, 171–200), *prototype `.env.local`* (line 208), *remote/GitHub* (lines 257–274). Refinement isolated the change to 244–255 plus an additive authority resolver, with an explicit do-not-touch list. **Finding:** the block is a literal string list with first-match `-quit` — no authority input whatsoever.

**Cycle 2 — Authority-source options.** Five models built (A–E). Critic scored each on canonicity, product-branch presence, staleness, self-authorization, reservation-leak, network need. Refinement retained **E (composition)** and rejected A–D individually — but only *after* discovering that no single surface is both canonical and complete: the manifest has domains but is branch-divergent; the records have roots but no paths. Composition is forced by the artifacts, not chosen for elegance.

**Cycle 3 — Cross-branch lookup.** Falsified six scenarios. The **stale remote-tracking ref** case proved decisive: I measured 4/4/4/8-slot manifest divergence across branches, so local-only reads are actively wrong rather than merely unavailable. **Also falsified:** `main` has no portfolio metadata, and bootstrap is *not* a descendant of main. Refinement produced the 10-row fail-closed lookup table with distinct reason codes and pinned-wins precedence.

**Cycle 4 — Path authorization.** Attacked with 8 vectors. Prefix confusion (`src/gate1evil`) is defeated structurally by segment matching. The subtlest attack — **nested ownership** — surfaced the D/G `tests/vip_fvs/**` conflict already recorded in the manifest as `KNOWN_PATH_OWNERSHIP_CONFLICT_RECORDED`; the design escalates it to a runtime `PATH_OWNERSHIP_CONFLICT` rather than silently resolving it, consistent with the manifest's own deferral. **Design-only reservations** handled by construction: reservations are never read as domains.

**Cycle 5 — Compatibility/migration.** Applied to A–H. **Critical measured outcome:** under the design, 75 of 88 `src/**` files authorize and **12 do not**. Critic verified G/H stay non-writable (reserved blobs byte-identical, `implementation_authorized: false`), the four unrelated failures stay independent, and no network is required. Refinement produced the "no hidden widening" guarantee — with the honest caveat that the failure *count* rises from 1 to 12 because the current check hides 11 of them.

**Cycle 6 — Architecture composition.** Critic asked whether the design needs a new main contract, shared config, README edits, bootstrap pin injection, runtime env parameter, or layout assumption. **Answer:** none, if the authority locator is a named ref resolved locally. Classification settled at `BOUNDED`. Rejected alternatives preserved above. **Escalation raised:** the B/C/E/F authority-marker gap and the 12-file pre-portfolio gap are authority-*content* decisions the root must not make unilaterally.

---

## SECURITY_FALSIFICATION_RESULTS

| Attack | Outcome |
|---|---|
| Unauthorized new `src/foo/**` | **Refused** — no domain match |
| Create-then-auto-authorize | **Refused** — authority from pinned ref, never from existence |
| Stale task packet | **Refused** — packets are not a domain source |
| Stale remote-tracking bootstrap ref | **Refused** — resolved digest must equal pin |
| Absent admin ref | **Refused** — `AUTHORITY_REF_UNAVAILABLE` |
| Malformed JSON | **Refused** — `AUTHORITY_MALFORMED`, no partial parse |
| `implementation_authorized: false` | **Refused** — G/H inert |
| Reservation without authority | **Refused** — reservations excluded by construction |
| Path broader than grant | **Refused** — exact-segment containment |
| Glob traversal / `..` | **Refused** — segments rejected pre-match |
| Symlink escape | **Refused** — not followed; realpath bounded |
| Wrong portfolio/root packet | **Refused** — `portfolio_id`/`root_id` bound to anchor |
| Branch claims another root's packet | **Refused** — local copies are non-authoritative |
| Historical vs additive authority | **Distinguished** — v1 preserved unchanged; v2 additive; both read; neither rewrites the other |
| Approved path after authority changes | **Detected** — digest mismatch + regression reason |
| Multiple roots, disjoint domains | **Supported**; overlap ⇒ `PATH_OWNERSHIP_CONFLICT` |
| Design-only G/H become writers | **Prevented** — dual gate (no domains + explicit false) |

**One residual, unresolvable-by-design risk (reported, not hidden):** the pinned authority ref is a *trust anchor*. If the owner amends authority on bootstrap without updating the pin, the verifier reads stale authority. Mitigated by reporting the resolved `(ref, commit, blob)` triple on every run and by a regression check — but not eliminated. Trust anchors cannot be self-validating.

---

## OPEN_OWNER_DECISIONS

1. **The 12-file pre-portfolio gap (blocking).** `src/vip_fvs/{__init__,local_preview,pilot_authorization,pilot_report,real_plan,real_preview_qc,real_preview_receipt,real_preview_verifier,real_receipt,real_source_probe,real_source_service,review_bundle}.py` are integrated at `main` from owner commit `4c4d224a` but appear in **no** declared write domain. Options: **(a)** accept them as unauthorized and let the verifier report 12 failures truthfully (consistent with "EXIT 0 is not the objective"); **(b)** issue a bounded owner authority amendment covering the real-source FVS surface as grantor lineage; **(c)** defer to a separate ENABLE reconciliation. **The root cannot choose this — it is owner authority.**
2. **B/C/E/F implementation-authority encoding (blocking classification).** B and C are `TERMINAL_COMPLETE` with **absent** `implementation_authorized`, **absent** `authorized_by_owner_on`, and **no** authority-record listing. E and F have owner-recorded scope and domains but no implementation marker. Adopt the fail-closed predicate (deny unmarked roots) or amend the records with explicit markers?
3. **Ratify the authority predicate.** The design's "positive proof required, absent ≠ granted" rule is the load-bearing safety decision.
4. **Ratify the runtime precondition** that the bootstrap admin ref must be fetched locally before verification.
5. **Confirm `AUTHORIZED_HISTORICAL`** as an accepted third verdict.
6. **Confirm enumeration change** from one reported path to all paths, accepting a higher reported failure count.
7. **Confirm the embedded authorization table** over a new repo-root config file.

---

## NEXT_STEP_AFTER_OWNER_APPROVAL

On approval, the sequence is: owner resolves D1 and D2 (authority content) → writes the Root-H specification → writing-plans for the bounded verifier+test surface → TDD implementation on `execution/execution-portfolio-20260924-v1/workspace-verifier-authorization` from base `d3b477db` → verification reported **without** an EXIT-0 objective, with branch≠main, reference-pack, and `.env.local` expected to remain red and independently observable.

```
NEXT_STEP_AFTER_OWNER_APPROVAL=owner resolves D1 (12-file pre-portfolio authority gap) and D2 (B/C/E/F authority markers), then authorizes the Root-H spec
```

---

**No implementation. No script edit. No test written. No spec file. No implementation plan. No main mutation. No attempt to make `verify-workspace.sh` exit 0. `.agents/**` unmodified and uncommitted. Zero repository writes — this turn was read-only.**

STOP.